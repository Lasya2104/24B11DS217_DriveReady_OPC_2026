
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

BACKEND_API_URL = os.getenv(
    "BACKEND_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


async def check_backend_health():
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            f"{BACKEND_API_URL}/api/health"
        )
        response.raise_for_status()
        return response.json()


async def create_booking_request(booking_details: dict):
    token = os.getenv("BOT_SERVICE_TOKEN")

    if not token:
        raise ValueError("BOT_SERVICE_TOKEN missing in Demo_bot .env")

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            f"{BACKEND_API_URL}/api/bot/bookings",
            json=booking_details,
            headers={
                "X-Bot-Service-Token": token
            },
        )

        response.raise_for_status()
        return response.json()

async def check_bot_connection():
    token = os.getenv("BOT_SERVICE_TOKEN")

    if not token:
        raise ValueError("BOT_SERVICE_TOKEN missing in Demo_bot .env")

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            f"{BACKEND_API_URL}/api/bot/health",
            headers={
                "X-Bot-Service-Token": token
            }
        )

        response.raise_for_status()
        return response.json()

async def get_assignable_technicians(booking_id: int):
    token = os.getenv("BOT_SERVICE_TOKEN")

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(
            f"{BACKEND_API_URL}/api/bot/bookings/{booking_id}/technicians",
            headers={"X-Bot-Service-Token": token},
        )
        response.raise_for_status()
        return response.json()