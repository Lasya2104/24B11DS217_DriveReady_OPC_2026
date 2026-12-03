
import os
import csv
from pathlib import Path
from datetime import datetime

import chromadb
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.tools import tool


# ==========================================
# 1. PROJECT PATHS AND ENVIRONMENT
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

ENV_PATH = BASE_DIR.parent / ".env"
load_dotenv(ENV_PATH)

ORDERS_FILE = DATA_DIR / "orders.csv"
INVOICE_DIR = DATA_DIR / "invoices"
CHROMA_DIR = DATA_DIR / "chroma"

INVOICE_DIR.mkdir(exist_ok=True)


# ==========================================
# 2. INITIALIZE GROQ LLM
# ==========================================

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0
)


# ==========================================
# 3. BAKERY MENU AND BUSINESS HOURS
# ==========================================

MENU = {
    "plum cake": 500,
    "chocolate cake": 650,
    "cupcake": 80,
    "vanilla cake": 450,
    "red velvet cake": 750
}

HOURS = {
    "Monday-Saturday": "9 AM to 8 PM",
    "Sunday": "10 AM to 6 PM"
}


# ==========================================
# 4. BAKERY FAQ KNOWLEDGE BASE
# ==========================================

FAQS = {
    "faq1": "Sweet Crumbs Home Bakery is located in Rajahmundry.",
    "faq2": "Our bakery is open Monday to Saturday from 9 AM to 8 PM.",
    "faq3": "On Sundays, our bakery is open from 10 AM to 6 PM.",
    "faq4": "Plum cake costs Rs. 500.",
    "faq5": "Chocolate cake costs Rs. 650.",
    "faq6": "Cupcakes cost Rs. 80 each.",
    "faq7": "All cakes are available in eggless versions.",
    "faq8": "Customers should place cake orders at least 24 hours in advance.",
    "faq9": "Customers can collect their orders directly from the bakery.",
    "faq10": "Delivery availability depends on the customer's location.",
    "faq11": "Custom cake designs can be requested in advance.",
    "faq12": "Bulk orders should be discussed with the bakery owner in advance."
}


# ==========================================
# 5. INITIALIZE CHROMADB
# ==========================================

client = chromadb.PersistentClient(
    path=str(CHROMA_DIR)
)

faq_collection = client.get_or_create_collection(
    name="sweet_crumbs_faq"
)

faq_collection.upsert(
    ids=list(FAQS.keys()),
    documents=list(FAQS.values())
)


# ==========================================
# 6. GET CAKE PRICE TOOL
# ==========================================

@tool
def get_price(item: str) -> str:
    """Get the price of a cake from the bakery menu."""

    price = MENU.get(item.lower().strip())

    if price is None:
        return "Sorry, this cake is not available."

    return f"The price of {item} is Rs. {price}."


# ==========================================
# 7. CHECK BAKERY OPENING HOURS TOOL
# ==========================================

@tool
def is_open() -> str:
    """Get the bakery's opening hours."""

    return (
        "Sweet Crumbs Home Bakery timings:\n"
        "Monday to Saturday: 9 AM to 8 PM\n"
        "Sunday: 10 AM to 6 PM"
    )


# ==========================================
# 8. SEARCH FAQ TOOL
# ==========================================

@tool
def search_faq(query: str) -> str:
    """Search the bakery FAQ knowledge base for customer questions."""

    results = faq_collection.query(
        query_texts=[query],
        n_results=3
    )

    documents = results.get("documents", [[]])[0]

    if not documents:
        return "No matching information found. Please contact the bakery owner."

    return "\n".join(documents)


# ==========================================
# 9. SAVE APPROVED ORDER
# ==========================================

def save_order(order: dict) -> str:
    """Save an approved customer order to CSV."""

    file_exists = ORDERS_FILE.exists()

    row = {
        "name": order["name"],
        "item": order["item"],
        "quantity": order.get("qty", order.get("quantity", 1)),
        "date": order["date"],
        "eggless": order["eggless"],
        "total": order["total"],
        "status": "Approved"
    }

    with open(
        ORDERS_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "name",
                "item",
                "quantity",
                "date",
                "eggless",
                "total",
                "status"
            ]
        )

        if not file_exists or ORDERS_FILE.stat().st_size == 0:
            writer.writeheader()

        writer.writerow(row)

    return "Approved order successfully saved!"


# ==========================================
# 10. GENERATE CUSTOMER INVOICE
# ==========================================

def generate_invoice(order: dict) -> str:
    """Generate a text invoice for an approved order."""

    invoice_name = (
        f"invoice_{datetime.now().strftime('%Y%m%d%H%M%S%f')}.txt"
    )

    invoice_path = INVOICE_DIR / invoice_name

    quantity = order.get("qty", order.get("quantity", 1))

    with open(invoice_path, "w", encoding="utf-8") as file:

        file.write("SWEET CRUMBS - INVOICE\n")
        file.write("========================\n")
        file.write(f"Customer: {order['name']}\n")
        file.write(f"Cake: {order['item']}\n")
        file.write(f"Quantity: {quantity}\n")
        file.write(f"Pickup Date: {order['date']}\n")
        file.write(f"Eggless: {order['eggless']}\n")
        file.write(f"Total: Rs. {order['total']}\n")
        file.write("Status: Approved\n")

    return f"Invoice generated successfully: {invoice_path.name}"


print("Sweet Crumbs tools initialized successfully!")
print("Groq LLM, bakery tools and ChromaDB FAQ are ready.")
