from booking_extractor import extract_booking_details


# AC SERVICE QUESTIONS
SERVICE_FIELD_QUESTIONS = {
    "problem_description": (
        "Mee AC lo em problem vastondi? "
        "Cooling problem, water leakage, unusual noise, "
        "AC not starting, or vere issue aa?"
    ),

    "service_type": (
        "Meeku ye service kavali? "
        "AC repair, installation, general servicing, or gas filling?"
    ),

    "customer_name": "Mee name chepthara?",

    "customer_phone": "Mee contact phone number cheppandi.",

    "service_address": (
        "Service ekkada kavali? "
        "Complete address with area and city cheppandi."
    ),

    "service_date": (
        "Service ye date ki kavali? "
        "Example: 2026-12-04"
    ),

    "start_time": (
        "Meeku convenient time cheppandi. "
        "Example: 10:30 AM"
    ),
}


# AC PRODUCT BOOKING QUESTIONS
BOOKING_FIELD_QUESTIONS = {
    "ac_model": (
        "Meeru ye AC model book chesukovalani anukuntunnaru? "
        "AC brand and model name cheppandi."
    ),

    "customer_name": "Mee name chepthara?",

    "customer_phone": "Mee contact phone number cheppandi.",

    "service_address": (
        "AC delivery ekkada kavali? "
        "Complete address with area and city cheppandi."
    ),

    "service_date": (
        "AC booking ye date ki kavali? "
        "Example: 2026-12-04"
    ),

    "start_time": (
        "Meeku convenient time cheppandi. "
        "Example: 10:30 AM"
    ),
}


SERVICE_REQUIRED_FIELDS = [
    "problem_description",
    "service_type",
    "customer_name",
    "customer_phone",
    "service_address",
    "service_date",
    "start_time",
]


BOOKING_REQUIRED_FIELDS = [
    "ac_model",
    "customer_name",
    "customer_phone",
    "service_address",
    "service_date",
    "start_time",
]


def detect_booking_intent(message: str) -> bool:

    text = message.lower()

    booking_keywords = [
        "book",
        "booking",
        "schedule",
        "technician",
        "service kavali",
        "service cheyinchali",
        "book cheyyali",
    ]

    return any(
        keyword in text
        for keyword in booking_keywords
    )


def process_booking_message(
    message,
    existing_details=None,
    current_field=None,
    request_type="AC Service",
):

    existing = (existing_details or {}).copy()

    existing["request_type"] = request_type

    details = extract_booking_details(
        message,
        existing,
        current_field,
    )

    # Select the correct flow.
    if request_type == "Booking":

        required_fields = BOOKING_REQUIRED_FIELDS
        questions = BOOKING_FIELD_QUESTIONS

    else:

        required_fields = SERVICE_REQUIRED_FIELDS
        questions = SERVICE_FIELD_QUESTIONS

    # Find the next unanswered field.
    next_field = None

    for field in required_fields:

        value = getattr(details, field)

        if not value or not str(value).strip():

            next_field = field
            break

    # Ask the next question.
    if next_field:

        return {
            "details": details.model_dump(),
            "reply": questions[next_field],
            "ready_to_confirm": False,
            "next_field": next_field,
        }

    # Prepare the correct booking summary.
    if request_type == "Booking":

        summary = f"""
Please verify your AC booking details:

AC Model: {details.ac_model}
Customer Name: {details.customer_name}
Phone: {details.customer_phone}
Address: {details.service_address}
Booking Date: {details.service_date}
Preferred Time: {details.start_time}

Are all these details correct?

Reply YES to confirm or NO to cancel.
"""

    else:

        summary = f"""
Please verify your AC service details:

AC Problem: {details.problem_description}
Service Required: {details.service_type}
Customer Name: {details.customer_name}
Phone: {details.customer_phone}
Address: {details.service_address}
Service Date: {details.service_date}
Preferred Time: {details.start_time}

Are all these details correct?

Reply YES to confirm or NO to cancel.
"""

    return {
        "details": details.model_dump(),
        "reply": summary,
        "ready_to_confirm": True,
        "next_field": None,
    }