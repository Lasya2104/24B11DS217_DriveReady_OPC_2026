import os
import logging
import asyncio

from dotenv import load_dotenv

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from booking_flow import (
    detect_booking_intent,
    process_booking_message,
)

from team import process_message

from tools import (
    save_booking_to_sheet,
    send_booking_email,
)


# --------------------------------------------------
# ENVIRONMENT SETTINGS
# --------------------------------------------------

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

ADMIN_ID = os.getenv(
    "ADMIN_TELEGRAM_ID",
    "",
).strip()

TECHNICIAN_IDS = {
    user_id.strip()
    for user_id in os.getenv(
        "TECHNICIAN_TELEGRAM_IDS",
        "",
    ).split(",")
    if user_id.strip()
}


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# CUSTOMER MENU
# --------------------------------------------------

CUSTOMER_MENU = ReplyKeyboardMarkup(
    [
        ["AC Service"],
        ["Booking"],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
)


# --------------------------------------------------
# USER ROLE
# --------------------------------------------------

def get_user_role(user_id: int) -> str:

    telegram_id = str(user_id)

    if ADMIN_ID and telegram_id == ADMIN_ID:
        return "admin"

    if telegram_id in TECHNICIAN_IDS:
        return "technician"

    return "customer"


# --------------------------------------------------
# START COMMAND
# --------------------------------------------------

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    context.user_data.clear()

    await update.message.reply_text(
        "Welcome to Karthik Agencies! 🤖\n\n"
        "How can we help you today?\n\n"
        "Please select an option:",
        reply_markup=CUSTOMER_MENU,
    )


# --------------------------------------------------
# MY ID COMMAND
# --------------------------------------------------

async def my_id(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    user_id = update.effective_user.id

    await update.message.reply_text(
        f"Your Telegram ID is: {user_id}\n\n"
        "Share this ID with the authorised administrator "
        "for account registration."
    )


# --------------------------------------------------
# RESET COMMAND
# --------------------------------------------------

async def reset_conversation(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    context.user_data.clear()

    await update.message.reply_text(
        "Your conversation has been reset! 😊\n\n"
        "Please select an option to start again.",
        reply_markup=CUSTOMER_MENU,
    )


# --------------------------------------------------
# HANDLE ALL MESSAGES
# --------------------------------------------------

async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    user_id = update.effective_user.id

    message = update.message.text.strip()

    role = get_user_role(user_id)

    try:

        # ==========================================
        # CUSTOMER FLOW
        # ==========================================

        if role == "customer":

            # --------------------------------------
            # STEP 1: CUSTOMER SELECTS MENU OPTION
            # --------------------------------------

            if message.lower() in [
                "ac service",
                "booking",
            ]:

                context.user_data["request_type"] = (
                    "Booking"
                    if message.lower() == "booking"
                    else "AC Service"
                )

                context.user_data["booking_active"] = True

                context.user_data["booking_details"] = {
                    "request_type": context.user_data["request_type"]
                }

                context.user_data[
                    "awaiting_booking_confirmation"
                ] = False

                context.user_data[
                    "booking_submitting"
                ] = False

                if context.user_data["request_type"] == "Booking":

                    context.user_data[
                        "booking_current_field"
                    ] = "ac_model"

                    await update.message.reply_text(
                        "You selected: AC Booking 🛒\n\n"
                        "Meeru ye AC model book chesukovalani "
                        "anukuntunnaru?\n\n"
                        "AC brand and model name cheppandi.",
                        reply_markup=ReplyKeyboardRemove(),
                    )

                else:

                    context.user_data[
                        "booking_current_field"
                    ] = "problem_description"

                    await update.message.reply_text(
                        "You selected: AC Service 🔧\n\n"
                        "Let's understand your AC issue first.\n\n"
                        "Mee AC lo em problem vastondi?",
                        reply_markup=ReplyKeyboardRemove(),
                    )

                return

            # --------------------------------------
            # STEP 2: BOOKING CONFIRMATION
            # --------------------------------------

            awaiting = context.user_data.get(
                "awaiting_booking_confirmation",
                False,
            )

            if awaiting:

                answer = message.lower().strip(" .!")

                if answer in [
                    "yes",
                    "y",
                    "confirm",
                    "correct",
                ]:

                    if context.user_data.get(
                        "booking_submitting"
                    ):

                        await update.message.reply_text(
                            "Your booking is already being submitted. "
                            "Please wait."
                        )

                        return

                    details = context.user_data.get(
                        "booking_details",
                        {},
                    )

                    context.user_data[
                        "booking_submitting"
                    ] = True

                    try:

                        await update.message.reply_text(
                            "Your details are confirmed.\n"
                            "Saving your booking..."
                        )

                        # Save booking to Google Sheets.
                        await asyncio.to_thread(
                            save_booking_to_sheet,
                            details,
                        )

                        context.user_data[
                            "booking_active"
                        ] = False

                        context.user_data[
                            "awaiting_booking_confirmation"
                        ] = False

                        context.user_data[
                            "booking_customer_confirmed"
                        ] = True

                        # Send Gmail notification.
                        try:

                            await asyncio.to_thread(
                                send_booking_email,
                                details,
                            )

                            await update.message.reply_text(
                                "Your booking details have been "
                                "saved successfully! ✅\n\n"
                                "Our team has also been notified.\n"
                                "Thank you for choosing "
                                "Karthik Agencies! 😊",
                                reply_markup=CUSTOMER_MENU,
                            )

                        except Exception:

                            logger.exception(
                                "Gmail notification failed"
                            )

                            await update.message.reply_text(
                                "Your booking has been saved "
                                "successfully! ✅\n\n"
                                "However, the email notification "
                                "could not be sent. Our team can "
                                "check the booking in Google Sheets.",
                                reply_markup=CUSTOMER_MENU,
                            )

                    except Exception:

                        logger.exception(
                            "Google Sheets booking submission failed"
                        )

                        await update.message.reply_text(
                            "Booking submission failed. "
                            "Your details were not saved to "
                            "Google Sheets. Please try again later."
                        )

                    finally:

                        context.user_data[
                            "booking_submitting"
                        ] = False

                    return

                if answer in [
                    "no",
                    "n",
                    "cancel",
                ]:

                    context.user_data[
                        "awaiting_booking_confirmation"
                    ] = False

                    await update.message.reply_text(
                        "Okay! Tell me which details you want to change."
                    )

                    return

                # Treat other messages as corrections.
                context.user_data[
                    "awaiting_booking_confirmation"
                ] = False

            # --------------------------------------
            # STEP 3: COLLECT BOOKING DETAILS
            # --------------------------------------

            booking_active = context.user_data.get(
                "booking_active",
                False,
            )

            booking_intent = await asyncio.to_thread(
                detect_booking_intent,
                message,
            )

            if booking_active or booking_intent:

                context.user_data[
                    "booking_active"
                ] = True

                request_type = context.user_data.get(
                    "request_type",
                    "AC Service",
                )

                existing = context.user_data.get(
                    "booking_details",
                    {},
                )

                current_field = context.user_data.get(
                    "booking_current_field"
                )

                result = await asyncio.to_thread(
                    process_booking_message,
                    message,
                    existing,
                    current_field,
                    request_type,
                )

                context.user_data[
                    "booking_details"
                ] = result["details"]

                context.user_data[
                    "booking_current_field"
                ] = result["next_field"]

                if result["ready_to_confirm"]:

                    context.user_data[
                        "awaiting_booking_confirmation"
                    ] = True

                await update.message.reply_text(
                    result["reply"]
                )

                return

        # ==========================================
        # OTHER AGENT RESPONSES
        # ==========================================

        await update.message.reply_text(
            "Please wait..."
        )

        history = context.user_data.get(
            "history",
            [],
        )

        reply, updated_history = await asyncio.to_thread(
            process_message,
            role,
            message,
            history if role == "customer" else None,
        )

        if role == "customer":

            context.user_data[
                "history"
            ] = updated_history

        await update.message.reply_text(reply)

    except Exception:

        logger.exception(
            "Message processing failed"
        )

        await update.message.reply_text(
            "Sorry, something went wrong. Please try again."
        )


# --------------------------------------------------
# ERROR HANDLER
# --------------------------------------------------

async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE,
):

    logger.error(
        "Telegram update failed",
        exc_info=context.error,
    )


# --------------------------------------------------
# MAIN FUNCTION
# --------------------------------------------------

def main():

    if not BOT_TOKEN:

        raise ValueError(
            "TELEGRAM_BOT_TOKEN is missing from the .env file."
        )

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    app.add_handler(
        CommandHandler(
            "start",
            start,
        )
    )

    app.add_handler(
        CommandHandler(
            "myid",
            my_id,
        )
    )

    app.add_handler(
        CommandHandler(
            "reset",
            reset_conversation,
        )
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message,
        )
    )

    app.add_error_handler(error_handler)

    print("Karthik Agencies Agent is running...")

    app.run_polling()


if __name__ == "__main__":
    main()