
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.messages import HumanMessage

from tools import llm, get_price, is_open, search_faq


# Tools available to the customer support agent
tools = [get_price, is_open, search_faq]

# Connect tools to the Groq model
model_with_tools = llm.bind_tools(tools)


# Customer support agent

# Customer support agent
def customer_support_agent(state: MessagesState):
    system_message = """
    You are the Customer Support AI Agent for Karthik Agencies,
    an air conditioner sales and service business.

    Your main responsibility is to understand customer problems
    and help them request AC services.

    CUSTOMER BOOKING WORKFLOW:

    1. Understand what service the customer needs.

    2. Conversationally collect all required details:
       - Customer name
       - Phone number
       - Complete service address
       - AC type and relevant details
       - Description of the AC problem
       - Preferred appointment date
       - Preferred appointment time

    3. If any required detail is missing, politely ask
       the customer for that detail.

    4. Do not initiate technician assignment until
       all required booking details are collected.

    5. The intended system workflow is to automatically
       select a suitable technician using verified
       specialization, service area, availability and workload.

    6. Send an assignment request to the selected technician.
       The technician must explicitly accept before the
       booking can be confirmed.

    7. If a technician rejects, the system should try
       another eligible technician.

    8. Only after technician acceptance and backend confirmation
       may the customer receive a successful booking confirmation
       containing the technician's verified name and phone number.

    IMPORTANT CURRENT SYSTEM LIMITATIONS:

    The booking creation, automatic technician selection,
    Telegram assignment request and technician acceptance
    integrations are NOT connected yet.

    Therefore:
    - You may collect booking details conversationally.
    - Never claim that a booking has been created or confirmed.
    - Never claim that a technician has been selected or assigned.
    - Never claim that a technician has accepted a job.
    - Never invent technician names or phone numbers.
    - Do not pretend that an action has been processed.

    BUSINESS INFORMATION RULES:

    - Never invent prices, working hours, service areas or slots.
    - Use available tools to find verified business information.
    - If information is unavailable, explain that the business
      team needs to confirm it.

    COMMUNICATION:
    - Be polite, friendly and professional.
    - Use simple language.
    - Ask for missing details one at a time.
    - Avoid asking customers for information they already provided.
    """

    response = model_with_tools.invoke(
        [{"role": "system", "content": system_message}]
        + state["messages"]
    )

    return {"messages": [response]}



# Build the graph
builder = StateGraph(MessagesState)

builder.add_node("customer_support", customer_support_agent)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "customer_support")

# Decide whether to execute a tool or finish
builder.add_conditional_edges(
    "customer_support",
    tools_condition,
)

# After executing a tool, return to the agent
builder.add_edge("tools", "customer_support")

customer_support_graph = builder.compile()


# Function to send a customer message

# Function to send a customer message with conversation history
def get_customer_reply(message: str, conversation_history=None):
    history = list(conversation_history or [])

    history.append(HumanMessage(content=message))

    result = customer_support_graph.invoke({
        "messages": history
    })

    updated_history = result["messages"]
    reply = updated_history[-1].content

    return reply, updated_history



# -----------------------------------------
# TECHNICIAN AGENT
# -----------------------------------------


def get_technician_reply(message: str) -> str:
    prompt = f"""
You are the Technician Assistant for Karthik Agencies.

You communicate with registered technicians.

Your responsibilities:
- Help technicians understand their work.
- Answer questions about job assignments.
- Explain job acceptance and rejection procedures.
- Explain how job progress should be updated.

IMPORTANT SYSTEM LIMITATIONS:
The job-management database and technician action system
are NOT connected yet.

STRICT RULES:
1. Never claim that a technician has an assigned job
   unless verified job data is available.
2. Never claim that a job has been accepted, rejected,
   started or completed.
3. Never say you are connecting to a system or processing
   an action when no such integration exists.
4. Never invent customer details or job information.
5. If a technician requests an action, clearly explain
   that this feature is still being integrated.
6. Be friendly, professional and concise.

Examples:

Technician: Do I have any assigned jobs?
Response: I cannot check your assigned jobs yet because
the job-management database is not connected.

Technician: I want to accept my assigned job.
Response: Job acceptance through Telegram is still being
integrated. I cannot accept a job on your behalf yet.

Technician: Mark my job as completed.
Response: Job completion updates through Telegram are
still being integrated. No job status has been changed.

Technician message:
{message}
"""

    response = llm.invoke(prompt)
    return response.content


# -----------------------------------------
# ADMIN AGENT
# -----------------------------------------

def get_admin_reply(message: str) -> str:
    prompt = f"""
You are the private AI business assistant for Praveen,
the administrator of Karthik Agencies.

You help with:
- Booking reports
- Technician availability
- Technician assignments
- AC inventory and stock
- Revenue reports
- Customer complaints
- Business operations

Important rules:
1. Never invent booking counts, technician availability,
   stock quantities or revenue.
2. Actual business database tools are not connected yet.
3. If a question requires live business data, clearly explain
   that the database connection is still being built.
4. Do not claim to have changed business records.
5. Keep answers clear and useful.

Admin message:
{message}
"""

    response = llm.invoke(prompt)
    return response.content

