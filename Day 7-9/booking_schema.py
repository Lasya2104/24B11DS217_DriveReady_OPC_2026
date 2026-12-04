from pydantic import BaseModel


class BookingDetails(BaseModel):
    request_type: str | None = None
    ac_model: str | None = None

    customer_name: str | None = None
    customer_phone: str | None = None
    service_address: str | None = None

    service_type: str | None = None
    problem_description: str | None = None

    service_date: str | None = None
    start_time: str | None = None
    notes: str | None = None

    def missing_fields(self):

        if self.request_type == "Booking":
            required = [
                "ac_model",
                "customer_name",
                "customer_phone",
                "service_address",
                "service_date",
                "start_time",
            ]

        else:
            required = [
                "problem_description",
                "service_type",
                "customer_name",
                "customer_phone",
                "service_address",
                "service_date",
                "start_time",
            ]

        return [
            field for field in required
            if not getattr(self, field)
            or not str(getattr(self, field)).strip()
        ]

    def is_complete(self):
        return len(self.missing_fields()) == 0