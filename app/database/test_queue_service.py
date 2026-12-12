from datetime import date

from app.database.connection import SessionLocal
from app.services.queue_service import (
    update_queue_status,
    get_doctor_daily_queue
)


def test_queue_service():

    db = SessionLocal()

    try:

        # Test token status update
        token = update_queue_status(
            db=db,
            token_id=1,
            new_status="in_consultation"
        )

        print("Token status updated:", token.status)

        # Retrieve doctor's daily queue
        queue = get_doctor_daily_queue(
            db=db,
            doctor_id=1,
            queue_date=date(2026, 12, 2)
        )

        print("\nDoctor's Daily Queue")

        for item in queue:

            print(
                f"Token: {item.token_number} | "
                f"Status: {item.status}"
            )

    except Exception as error:

        print("Test failed:", error)

    finally:

        db.close()


if __name__ == "__main__":
    test_queue_service()