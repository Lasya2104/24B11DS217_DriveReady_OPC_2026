
# Day 8 – Sweet Crumbs Multi-Agent AI Workforce

## 1. Project Overview

Sweet Crumbs Multi-Agent AI Workforce is an AI-powered bakery management system built using **LangChain and LangGraph**.

The project organizes multiple specialized AI agents into a coordinated workforce to handle customer queries, sales assistance, marketing content generation, order approval, and order processing.

It combines AI-powered customer assistance with practical business automation and human-in-the-loop decision-making.

## 2. Objectives

- Build a coordinated multi-agent AI workforce.
- Assign specialized responsibilities to individual agents.
- Use a supervisor to manage agent communication and workflow routing.
- Automate customer support and sales-related queries.
- Generate promotional marketing content.
- Implement human approval before order processing.
- Store approved orders and generate invoices.
- Maintain logs for workflow monitoring.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| LangChain | AI agent creation and tool integration |
| LangGraph | Multi-agent workflow orchestration |
| Groq LLM | Language model |
| Pydantic | Structured output validation |
| ChromaDB | FAQ vector storage and retrieval |
| CSV | Order record management |
| python-dotenv | Environment variable management |

## 4. Multi-Agent Workforce

The system consists of five specialized agents.

### 1. Sales and Support Agent
- Handles customer queries.
- Provides cake prices and bakery information.
- Uses bakery tools to retrieve accurate information.
- Collects customer order details.

### 2. Marketing Agent
- Creates promotional content.
- Generates festival campaign ideas.
- Suggests hashtags, captions, and calls to action.
- Prepares social media marketing drafts.

### 3. Owner Approval Agent
- Supports the order approval stage.
- Uses human-in-the-loop interaction.
- Waits for the owner's approval or rejection before proceeding.

### 4. Operations Agent
- Processes approved orders.
- Saves order details into a CSV file.
- Generates customer invoices.
- Ensures declined orders are not processed.

### 5. Supervisor Agent
- Coordinates the complete workforce.
- Analyzes incoming customer requests.
- Routes tasks to the appropriate agent.
- Controls workflow transitions.
- Determines when the workflow should finish.

## 5. LangGraph Workflow

The supervisor coordinates the agents using a state-based workflow.

1. Customer submits a request.
2. Supervisor analyzes the request.
3. Request is routed to the Sales or Marketing Agent.
4. Sales Agent collects and validates order details when an order is requested.
5. Completed orders are sent for owner approval.
6. Owner approves or declines the order.
7. Approved orders are processed by Operations.
8. Declined orders are stopped without saving.
9. The workflow completes and returns a response.

## 6. Shared State Management

A shared state is used to maintain information between workflow nodes.

Important state fields include:

- `message` – Customer input.
- `reply` – Agent response.
- `order` – Extracted order details.
- `approved` – Owner approval status.
- `invoice` – Generated invoice information.
- `post` – Marketing content.
- `done` – Completed workflow stages.
- `next` – Next workflow destination.
- `reason` – Routing explanation.

## 7. Human-in-the-Loop Approval

LangGraph's `interrupt()` mechanism pauses the workflow and requests owner approval.

- If the owner enters `yes`, the workflow continues to Operations.
- If the owner enters `no`, the order is declined.
- Only approved orders are saved and invoiced.

This ensures that order processing does not happen without human authorization.

## 8. Bakery Tools and FAQ Retrieval

The project integrates custom tools:

- `get_price()` – Retrieves cake prices.
- `is_open()` – Provides bakery operating hours.
- `search_faq()` – Retrieves relevant bakery information.

ChromaDB stores bakery FAQs in a persistent vector collection and supports semantic retrieval.

## 9. Order Management

Approved orders are stored in:

`data/orders.csv`

The CSV contains:
- Customer name
- Cake item
- Quantity
- Pickup date
- Eggless preference
- Total amount
- Order status

Invoices are generated as text files inside:

`data/invoices/`

Declined orders are not added to the order records and do not receive invoices.

## 10. Logging and Error Handling

The project uses Python logging to record workflow activities in:

`team.log`

It also includes:
- Workflow recursion limits.
- `GraphRecursionError` handling.
- Input and order validation.
- Error handling for workflow execution.

## 11. Project Structure

```text
Day8/
│
├── app.py
├── agents.py
├── team.py
├── tools.py
├── requirements.txt
├── README.md
├── team.log
│
└── data/
    ├── orders.csv
    ├── invoices/
    └── chroma/
```

## 12. Installation and Execution

### Step 1: Create and activate virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 2: Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 3: Configure Groq API key

Create a `.env` file in the parent `ai-first-class` directory:

```env
GROQ_API_KEY=your_groq_api_key
```

Keep the API key private. Do not upload `.env` to GitHub.

### Step 4: Run the application

```powershell
python app.py
```

## 13. Testing

The following scenarios were tested:

| Test Scenario | Expected Result |
|---|---|
| Cake price query | Sales Agent provides price |
| Complete customer order | Order details extracted |
| Owner approves order | CSV record and invoice generated |
| Owner declines order | No order saved or invoice generated |
| Marketing request | Promotional campaign generated |
| FAQ retrieval | Relevant bakery information returned |
| Workflow logging | Activities recorded in team.log |

## 14. Key Learning Outcomes

- Understanding multi-agent AI systems.
- Creating agents with LangChain.
- Orchestrating workflows using LangGraph.
- Implementing supervisor-based routing.
- Managing shared state between agents.
- Integrating custom tools.
- Using structured outputs with Pydantic.
- Implementing human-in-the-loop approval.
- Working with ChromaDB for semantic retrieval.
- Automating order storage and invoice generation.
- Handling workflow errors and logging.

## 15. Conclusion

Sweet Crumbs Multi-Agent AI Workforce demonstrates how multiple specialized AI agents can collaborate under a supervisor to automate real-world bakery operations.

The project combines customer support, marketing assistance, human approval, and order management into a coordinated AI-powered workflow using LangChain and LangGraph.
