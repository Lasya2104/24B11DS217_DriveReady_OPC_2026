
import logging
from typing import TypedDict, Literal, Optional

from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError

from agents import (
    llm,
    sales_agent,
    marketing_agent,
    approval_agent
)

from tools import MENU, save_order, generate_invoice


# ==========================================
# 1. LOGGING
# ==========================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    handlers=[
        logging.FileHandler("team.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

log = logging.getLogger("sweet_crumbs")


# ==========================================
# 2. ORDER DATA MODEL
# ==========================================

class Order(BaseModel):
    name: str
    item: str
    qty: int = Field(ge=1)
    date: str
    eggless: bool



class OrderCheck(BaseModel):
    complete: bool
    name: Optional[str] = None
    item: Optional[str] = None
    qty: Optional[int] = None
    date: Optional[str] = None
    eggless: Optional[bool] = None
    missing_fields: list[str] = Field(default_factory=list)



# ==========================================
# 3. SHARED TEAM STATE
# ==========================================

class TeamState(TypedDict, total=False):
    message: str
    reply: str
    order: dict
    approved: bool
    invoice: str
    post: str
    done: list
    next: str
    reason: str


# ==========================================
# 4. SUPERVISOR NODE
# ==========================================

def supervisor_node(state: TeamState):

    done = state.get("done", [])

    if "approved" in state:
        if state["approved"]:
            next_step = "operations"
        else:
            next_step = "decline"

        reason = "Owner approval decision received."

    elif state.get("order"):
        next_step = "owner_approval"
        reason = "Complete order requires owner approval."

    elif "sales" in done or "marketing" in done:
        next_step = "FINISH"
        reason = "Agent completed the customer request."

    else:

        prompt = f"""
        Classify this customer request into exactly one category:
        sales, marketing, FINISH.

        Sales: cake prices, questions and new orders.
        Marketing: advertisements, promotions and captions.
        FINISH: unrelated requests.

        Customer request: {state.get('message', '')}

        Return only the category.
        """

        result = llm.invoke(prompt)
        next_step = result.content.strip().lower()

        if next_step not in ["sales", "marketing", "FINISH"]:
            next_step = "sales"

        reason = "Selected agent based on customer request."

    log.info("Supervisor selected %s: %s", next_step, reason)

    return {
        "next": next_step,
        "reason": reason
    }


# ==========================================
# 5. SALES NODE
# ==========================================

def sales_node(state: TeamState):

    log.info("Sales Agent started.")

    result = sales_agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": state["message"]
            }
        ]
    })

    reply = result["messages"][-1].content

    extractor = llm.with_structured_output(OrderCheck)

    extraction_prompt = f"""
    Extract a cake order from this customer message.

    Required fields:
    - Customer name
    - Cake item
    - Quantity
    - Pickup date
    - Eggless preference

    Available cakes: {list(MENU.keys())}

    If the customer only asks a general question,
    set complete to false.

    Never invent missing information.
    Return missing fields when the order is incomplete.

    Customer message: {state['message']}
    """

    try:
        checked = extractor.invoke(extraction_prompt)

        if checked.complete:

            if any(value is None for value in [
                checked.name,
                checked.item,
                checked.qty,
                checked.date,
                checked.eggless
            ]):
                raise ValueError("Order details are incomplete.")

            item = checked.item.lower().strip()

            if item not in MENU:
                return {
                    "reply": "Sorry, this cake is not available.",
                    "done": state.get("done", []) + ["sales"]
                }

            if checked.qty <= 0:
                raise ValueError("Quantity must be greater than zero.")

            order = {
                "name": checked.name,
                "item": item,
                "qty": checked.qty,
                "date": checked.date,
                "eggless": "yes" if checked.eggless else "no",
                "total": MENU[item] * checked.qty
            }

            log.info("Complete order extracted successfully.")

            return {
                "order": order,
                "reply": reply,
                "done": state.get("done", []) + ["sales"]
            }

    except Exception as error:
        log.warning("Order extraction skipped: %s", error)

    log.info("Sales Agent completed a general enquiry.")

    return {
        "reply": reply,
        "done": state.get("done", []) + ["sales"]
    }



# ==========================================
# 6. MARKETING NODE
# ==========================================

def marketing_node(state: TeamState):

    log.info("Marketing Agent started.")

    result = marketing_agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": state["message"]
            }
        ]
    })

    reply = result["messages"][-1].content

    return {
        "reply": reply,
        "post": reply,
        "done": state.get("done", []) + ["marketing"]
    }


# ==========================================
# 7. OWNER APPROVAL NODE
# ==========================================

def owner_approval_node(state: TeamState):

    order = state["order"]

    log.info("Waiting for human owner approval.")

    decision = interrupt({
        "question": "Does the owner approve this order?",
        "order": order
    })

    approved = str(decision).strip().lower() in [
        "yes", "y", "approve", "approved"
    ]

    log.info("Owner approval result: %s", approved)

    return {
        "approved": approved,
        "reply": (
            "Order approved by the owner."
            if approved
            else "Sorry, the owner declined this order."
        )
    }


# ==========================================
# 8. OPERATIONS NODE
# ==========================================

def operations_node(state: TeamState):

    order = state["order"]

    log.info("Operations Agent processing approved order.")

    save_message = save_order(order)
    invoice_message = generate_invoice(order)

    log.info("Order saved and invoice generated.")

    return {
        "invoice": invoice_message,
        "reply": (
            "Your order has been approved successfully!\n"
            + save_message
            + "\n"
            + invoice_message
        ),
        "done": state.get("done", []) + ["operations"]
    }


# ==========================================
# 9. DECLINE NODE
# ==========================================

def decline_node(state: TeamState):

    log.info("Order declined. No order was saved.")

    return {
        "reply": "Sorry, the owner declined this order. No order was saved.",
        "done": state.get("done", []) + ["decline"]
    }


# ==========================================
# 10. ROUTING FUNCTION
# ==========================================

def route_supervisor(state: TeamState):
    return state["next"]


# ==========================================
# 11. BUILD LANGGRAPH
# ==========================================

workflow = StateGraph(TeamState)

workflow.add_node("supervisor", supervisor_node)
workflow.add_node("sales", sales_node)
workflow.add_node("marketing", marketing_node)
workflow.add_node("owner_approval", owner_approval_node)
workflow.add_node("operations", operations_node)
workflow.add_node("decline", decline_node)

workflow.add_edge(START, "supervisor")

workflow.add_conditional_edges(
    "supervisor",
    route_supervisor,
    {
        "sales": "sales",
        "marketing": "marketing",
        "owner_approval": "owner_approval",
        "operations": "operations",
        "decline": "decline",
        "FINISH": END
    }
)

workflow.add_edge("sales", "supervisor")
workflow.add_edge("marketing", "supervisor")
workflow.add_edge("owner_approval", "supervisor")

workflow.add_edge("operations", END)
workflow.add_edge("decline", END)


# ==========================================
# 12. COMPILE GRAPH WITH CHECKPOINTER
# ==========================================

memory = InMemorySaver()

graph = workflow.compile(checkpointer=memory)

print("Sweet Crumbs Multi-Agent Workflow Created Successfully!")
