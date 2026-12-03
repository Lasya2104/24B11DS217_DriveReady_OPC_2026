
from uuid import uuid4

from langgraph.types import Command
from langgraph.errors import GraphRecursionError

from team import graph


def display_approval(order):

    print("\n========== OWNER APPROVAL REQUIRED ==========")

    print("Customer:", order["name"])
    print("Cake:", order["item"])
    print("Quantity:", order["qty"])
    print("Pickup Date:", order["date"])
    print("Eggless:", order["eggless"])
    print("Total: Rs.", order["total"])


def run_customer_request(message):

    thread_id = str(uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id
        },
        "recursion_limit": 15
    }

    try:

        result = graph.invoke(
            {
                "message": message,
                "done": []
            },
            config=config
        )

        # Handle human approval interrupt
        while result.get("__interrupt__"):

            for interruption in result["__interrupt__"]:

                details = interruption.value

                order = details["order"]

                display_approval(order)

                decision = input(
                    "\nApprove this order? (yes/no): "
                ).strip().lower()

                result = graph.invoke(
                    Command(resume=decision),
                    config=config
                )

        print("\n========== AI WORKFORCE RESPONSE ==========")
        print(result.get("reply", "Request completed."))

        if result.get("invoice"):
            print("\nInvoice:", result["invoice"])

    except GraphRecursionError:

        print("\nWorkflow stopped: recursion limit reached.")

    except Exception as error:

        print("\nAn error occurred:", error)


def main():

    print("\n========================================")
    print("       SWEET CRUMBS AI WORKFORCE")
    print("========================================")

    print("Welcome to Sweet Crumbs Home Bakery!")

    while True:

        print("\n1. Chat with AI Workforce")
        print("2. Exit")

        choice = input("\nChoose an option: ").strip()

        if choice == "1":

            message = input("\nCustomer: ").strip()

            if message:
                run_customer_request(message)

        elif choice == "2":

            print("\nThank you for visiting Sweet Crumbs!")
            break

        else:

            print("\nInvalid choice. Select 1 or 2.")


if __name__ == "__main__":
    main()
