from sqlalchemy import select
from app.database.connection import SessionLocal

# Import models so SQLAlchemy can configure relationships
from app.models.user import User
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.doctor_schedule import DoctorSchedule
from app.models.appointment import Appointment
from app.models.queue_token import QueueToken

from datetime import datetime


def update_queue_status():

    db = SessionLocal()

    try:

        # Find the queue token for appointment ID 1
        token = db.execute(
            select(QueueToken).where(
                QueueToken.appointment_id == 1
            )
        ).scalar_one_or_none()

        if not token:
            print("Queue token not found.")
            return

        print("Current Token:", token.token_number)
        print("Current Status:", token.status)

        # Change status to called
        if token.status == "waiting":

            token.status = "called"
            token.called_at = datetime.now()

            db.commit()

            print("Patient called successfully!")

        else:

            print("Token is not in waiting status.")

        print("Updated Status:", token.status)

    except Exception as error:

        db.rollback()

        print("Queue update failed:", error)

    finally:

        db.close()


if __name__ == "__main__":
    update_queue_status()