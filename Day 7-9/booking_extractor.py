from booking_schema import BookingDetails


def extract_booking_details(
    conversation: str,
    existing_details: dict | None = None,
    current_field: str | None = None,
):
    updated = (existing_details or {}).copy()

    allowed_fields = {
        "ac_model",
        "problem_description",
        "service_type",
        "customer_name",
        "customer_phone",
        "service_address",
        "service_date",
        "start_time",
        "notes",
    }

    if current_field in allowed_fields:

        answer = conversation.strip()

        if answer.lower() not in [
            "skip",
            "none",
            "no notes",
            "no",
        ]:
            updated[current_field] = answer

    return BookingDetails(**updated)