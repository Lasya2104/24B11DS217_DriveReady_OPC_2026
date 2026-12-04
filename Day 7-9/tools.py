import os
import logging
import smtplib
import uuid

from pathlib import Path
from datetime import datetime
from email.message import EmailMessage

import chromadb
import gspread

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.tools import tool


# --------------------------------------------------
# ENVIRONMENT SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

logger = logging.getLogger("team")


# --------------------------------------------------
# CHROMADB KNOWLEDGE BASE
# --------------------------------------------------

chroma_client = chromadb.PersistentClient(
    path=str(BASE_DIR / "data" / "chroma")
)

faq_collection = chroma_client.get_or_create_collection(
    name="karthik_agencies_faqs"
)

FAQ_DOCUMENTS = [
    "Karthik Agencies provides air conditioner sales and service.",

    "Customers can request AC repair, installation, "
    "general servicing and gas filling.",

    "Before submitting an AC service request, collect the "
    "AC problem, required service, customer name, phone number, "
    "complete address, preferred date and preferred time.",

    "For AC product booking, collect the AC model, customer "
    "name, phone number, delivery address, preferred date "
    "and preferred time.",

    "A customer booking is submitted only after the customer "
    "reviews the booking details and explicitly confirms YES.",

    "Do not claim that a booking has been saved unless "
    "the Google Sheets operation succeeds.",

    "Do not invent prices, working hours, service areas "
    "or appointment availability. Ask the business team "
    "to confirm unverified information."
]

faq_collection.upsert(
    ids=[
        "business_intro",
        "available_services",
        "service_booking_details",
        "product_booking_details",
        "customer_confirmation",
        "booking_status",
        "unverified_information",
    ],
    documents=FAQ_DOCUMENTS,
)


# --------------------------------------------------
# GROQ CONFIGURATION
# --------------------------------------------------

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise RuntimeError(
        "GROQ_API_KEY is missing. Check your .env file."
    )

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    api_key=GROQ_API_KEY,
)


# --------------------------------------------------
# BUSINESS INFORMATION
# --------------------------------------------------

BUSINESS_NAME = "Karthik Agencies"
BUSINESS_TYPE = "Air conditioner sales and service"

BUSINESS_INFO = {
    "name": BUSINESS_NAME,
    "type": BUSINESS_TYPE,
    "prices": "Not configured yet. Confirm with the owner.",
    "working_hours": "Not configured yet. Confirm with the owner.",
    "service_areas": "Not configured yet. Confirm with the owner.",
}


# --------------------------------------------------
# CUSTOMER INFORMATION TOOLS
# --------------------------------------------------

@tool
def get_price(item_or_service: str) -> str:
    """Check the price of an AC product or service."""

    return (
        f"Verified pricing for '{item_or_service}' is not "
        "configured yet. Please confirm the price with "
        "Karthik Agencies."
    )


@tool
def is_open() -> str:
    """Check Karthik Agencies' current business working hours."""

    return (
        "Verified working hours are not configured yet. "
        "Please confirm the timings with Karthik Agencies."
    )


@tool
def search_faq(question: str) -> str:
    """Search Karthik Agencies' stored business knowledge."""

    try:

        results = faq_collection.query(
            query_texts=[question],
            n_results=3,
        )

        documents = results.get("documents", [[]])[0]

        if documents:

            return "\n".join(
                f"- {document}" for document in documents
            )

    except Exception:

        logger.exception("ChromaDB FAQ search failed")

    return (
        "I could not find verified information. "
        "Please ask the Karthik Agencies team to confirm."
    )


# --------------------------------------------------
# GOOGLE SHEETS CONFIGURATION
# --------------------------------------------------

CREDENTIALS_FILE = BASE_DIR / "credentials.json"

SPREADSHEET_ID = os.getenv("SHEET_ID")

WORKSHEET_NAME = "Bookings"


def get_customers_sheet():

    if not CREDENTIALS_FILE.exists():

        raise FileNotFoundError(
            f"Google credentials file not found: {CREDENTIALS_FILE}"
        )

    if not SPREADSHEET_ID:

        raise RuntimeError(
            "SHEET_ID is missing in the .env file."
        )

    gc = gspread.service_account(
        filename=str(CREDENTIALS_FILE)
    )

    spreadsheet = gc.open_by_key(SPREADSHEET_ID)

    worksheet = spreadsheet.worksheet(WORKSHEET_NAME)

    return worksheet


# --------------------------------------------------
# SAVE CUSTOMER BOOKING TO GOOGLE SHEETS
# --------------------------------------------------

def normalize_header(header):

    return "".join(
        character.lower()
        for character in str(header)
        if character.isalnum()
    )


def save_booking_to_sheet(booking: dict):

    worksheet = get_customers_sheet()

    headers = worksheet.row_values(1)

    expected_headers = [
        "Booking ID",
        "Customer Name",
        "Phone Number",
        "Address",
        "AC Problem",
        "Service Type",
        "Service Date",
        "Preferred Time",
        "Booking Status",
        "Created At",
        "Request Type",
        "AC Model",
    ]

    if not headers:

        headers = expected_headers.copy()

        worksheet.update(
            range_name="A1:L1",
            values=[headers],
        )

    else:

        # Add new columns without disturbing existing columns.
        normalized_headers = [
            normalize_header(header)
            for header in headers
        ]

        for header in expected_headers:

            if normalize_header(header) not in normalized_headers:

                headers.append(header)

                worksheet.update_cell(
                    1,
                    len(headers),
                    header,
                )

                normalized_headers.append(
                    normalize_header(header)
                )

    booking_id = (
        "KA-"
        + datetime.now().strftime("%Y%m%d%H%M%S")
        + "-"
        + uuid.uuid4().hex[:4].upper()
    )

    created_at = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    booking_values = {
        "bookingid": booking_id,
        "customername": booking.get("customer_name", ""),
        "phonenumber": booking.get("customer_phone", ""),
        "address": booking.get("service_address", ""),
        "acproblem": booking.get("problem_description", ""),
        "servicetype": booking.get("service_type", ""),
        "servicedate": booking.get("service_date", ""),
        "preferredtime": booking.get("start_time", ""),
        "bookingstatus": "Submitted",
        "createdat": created_at,
        "requesttype": booking.get("request_type", ""),
        "acmodel": booking.get("ac_model", ""),
    }

    row = []

    for header in headers:

        normalized = normalize_header(header)

        row.append(
            booking_values.get(normalized, "")
        )

    worksheet.append_row(
        row,
        value_input_option="USER_ENTERED",
    )

    logger.info(
        "Booking %s successfully saved to Google Sheets.",
        booking_id,
    )

    return booking_id


# --------------------------------------------------
# GMAIL BOOKING NOTIFICATION
# --------------------------------------------------

def send_booking_email(booking: dict):

    required_variables = [
        "GMAIL_ADDRESS",
        "GMAIL_APP_PASSWORD",
        "OWNER_EMAIL",
    ]

    missing_variables = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:

        raise RuntimeError(
            "Missing Gmail settings in .env: "
            + ", ".join(missing_variables)
        )

    request_type = booking.get(
        "request_type",
        "AC Service",
    )

    if request_type == "Booking":

        booking_description = (
            f"AC Model: {booking.get('ac_model', '')}"
        )

        subject = "New AC Product Booking Received"

    else:

        booking_description = (
            f"AC Problem: {booking.get('problem_description', '')}\n"
            f"Service Required: {booking.get('service_type', '')}"
        )

        subject = "New AC Service Booking Received"

    msg = EmailMessage()

    msg["From"] = os.environ["GMAIL_ADDRESS"]
    msg["To"] = os.environ["OWNER_EMAIL"]

    msg["Subject"] = subject

    msg.set_content(
        f"""
New Karthik Agencies Booking

Request Type: {request_type}

{booking_description}

Customer Name: {booking.get('customer_name', '')}
Phone: {booking.get('customer_phone', '')}
Address: {booking.get('service_address', '')}
Date: {booking.get('service_date', '')}
Preferred Time: {booking.get('start_time', '')}
Notes: {booking.get('notes') or 'None'}
"""
    )

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=30,
    ) as server:

        server.login(
            os.environ["GMAIL_ADDRESS"],
            os.environ["GMAIL_APP_PASSWORD"],
        )

        server.send_message(msg)

    logger.info("Booking email notification sent.")