
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from agents import (
    get_customer_reply,
    get_technician_reply,
    get_admin_reply,
)


# Shared state used by all three agents
class TeamState(TypedDict):
    role: str
    message: str
    reply: str
    next: str
    history: list


# -----------------------------------------
# THREE AGENT NODES
# -----------------------------------------


def customer_agent(state: TeamState):
    reply, history = get_customer_reply(
        state["message"],
        state.get("history", [])
    )

    return {
        "reply": reply,
        "history": history,
        "next": "end",
    }



def technician_agent(state: TeamState):
    reply = get_technician_reply(state["message"])

    return {
        "reply": reply,
        "next": "end",
    }


def admin_agent(state: TeamState):
    reply = get_admin_reply(state["message"])

    return {
        "reply": reply,
        "next": "end",
    }


# -----------------------------------------
# SUPERVISOR
# -----------------------------------------

def supervisor(state: TeamState):
    role = state["role"]

    if role == "customer":
        return {"next": "customer"}

    elif role == "technician":
        return {"next": "technician"}

    elif role == "admin":
        return {"next": "admin"}

    else:
        return {
            "reply": "Access denied. Your Telegram account is not registered.",
            "next": "end",
        }


def route_to_agent(state: TeamState):
    return state["next"]


# -----------------------------------------
# BUILD THE TEAM GRAPH
# -----------------------------------------

builder = StateGraph(TeamState)

builder.add_node("supervisor", supervisor)
builder.add_node("customer", customer_agent)
builder.add_node("technician", technician_agent)
builder.add_node("admin", admin_agent)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route_to_agent,
    {
        "customer": "customer",
        "technician": "technician",
        "admin": "admin",
        "end": END,
    },
)

builder.add_edge("customer", END)
builder.add_edge("technician", END)
builder.add_edge("admin", END)

team_graph = builder.compile()


# -----------------------------------------
# MAIN FUNCTION
# -----------------------------------------

def process_message(
    role: str,
    message: str,
    history=None
):
    if role not in ["customer", "technician", "admin"]:
        return "Access denied.", history

    result = team_graph.invoke({
        "role": role,
        "message": message,
        "reply": "",
        "next": "",
        "history": history or [],
    })

    return result["reply"], result.get("history", history or [])
