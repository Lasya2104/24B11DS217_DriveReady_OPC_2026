🧁 Sweet Crumbs Home Bakery — Multi-Agent AI WorkforceAn end-to-end multi-agent AI workforce built with LangGraph, LangChain, and Groq, integrated with Telegram, Google Sheets, and Gmail.This project coordinates specialized AI agents under a central supervisor with Human-in-the-Loop (HITL) owner approval—ensuring no order is recorded or confirmed without the business owner's explicit sign-off.🏗️ System ArchitectureThe core agent graph operates independently of external interfaces using the Adapter Pattern:Customer (Telegram) ──▶ bot.py (Async Adapter) ──▶ LangGraph Supervisor Team
                                                         ├── Marketing Agent (Drafts promos)
                                                         ├── Sales & Support Agent (FAQs, Pricing, Draft Orders)
                                                         └── Owner Approval (HITL interrupt)
                                                               └── Operations Agent ──▶ Google Sheets + Gmail Invoice
Key CapabilitiesSupervisor Orchestration: Combines deterministic Python routing rules with structured LLM decision-making (Literal outputs) and recursion_limit loop protection.Human-in-the-Loop (HITL) Approval: Uses LangGraph interrupt() and Command(resume=...) with checkpoint persistence (InMemorySaver) to pause order execution until the owner taps Approve or Decline on Telegram.Non-Blocking Telegram Bot: Runs synchronous LangGraph workflows via asyncio.to_thread() so multiple customers can chat simultaneously without blocking.Resilient Storage & Invoicing: Appends confirmed orders to Google Sheets via a Google Cloud Service Account (with automatic fallback to local data/orders.csv) and emails formatted invoices via Gmail SMTP.Audit Logging: Logs every supervisor routing decision, agent action, and error to team.log.📂 Project Structuremy-ai-workforce/
├── bot.py              # Telegram bot front-end (handlers, async worker threads, inline approval buttons)
├── team.py             # TeamState contract, Supervisor node, conditional routing, compiled LangGraph
├── agents.py           # Marketing, Sales & Support, Owner Approval, Operations, and Decline nodes
├── tools.py            # Groq LLM setup, ChromaDB FAQ RAG, menu pricing, Google Sheets & Gmail adapters
├── app.py              # CLI terminal runner (for local testing without Telegram)
├── requirements.txt    # Python dependencies
├── .env                # Environment variables & secrets (ignored by Git)
├── credentials.json    # Google Cloud Service Account key (ignored by Git)
├── data/               # Local CSV fallback (orders.csv) & ChromaDB vector store
└── team.log            # Execution and routing logs (ignored by Git)
🚀 Setup & Installation1. Clone & Create Virtual Environmentgit clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Mac / Linux:
source .venv/bin/activate

pip install -r requirements.txt
2. Configure Environment Variables (.env)Create a .env file in the project root and add the following keys:GROQ_API_KEY=your_groq_api_key
TELEGRAM_BOT_TOKEN=your_botfather_token
OWNER_CHAT_ID=your_telegram_numeric_id
SHEET_ID=your_google_sheet_id
GMAIL_ADDRESS=your_sender_gmail@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
OWNER_EMAIL=owner_email@gmail.com
3. External Service SetupTelegram: Create a bot via @BotFather (/newbot) to get TELEGRAM_BOT_TOKEN. Send /myid to your running bot from the owner's phone to get OWNER_CHAT_ID.Google Sheets: Enable the Google Sheets API and Google Drive API in Google Cloud Console, create a Service Account, download the JSON key as credentials.json in the root folder, and share your target Google Sheet (with headers: name, item, qty, date, eggless, total) with the service account's client_email as Editor.Gmail: Enable 2-Step Verification on your Google Account and generate a 16-character App Password for GMAIL_APP_PASSWORD.▶️ Running the ApplicationRun via Telegram (Production / Capstone Mode):python bot.py
Run via Terminal (Local Testing Mode):python app.py
🧪 Example WorkflowsUser RoleSample InputSystem FlowCustomer"Do you deliver?"Supervisor → Sales & Support (RAG FAQ lookup) → FINISHCustomer"I'm Ravi, 2 eggless plum cakes for 24 Dec"Supervisor → Sales & Support (Pydantic order extraction) → Owner Approval (Telegram inline buttons) → Approve → Operations (Google Sheet row + Gmail invoice) → FINISHOwner"Write a Diwali offer post for plum cakes"Supervisor → Marketing (Drafts Instagram caption) → FINISH🛡️ Security NotesNever commit .env, credentials.json, or team.log to version control (already excluded via .gitignore).Owner privileges are verified strictly via OWNER_CHAT_ID rather than message text prefixes.
