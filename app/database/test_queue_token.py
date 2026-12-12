from datetime import date, time

from sqlalchemy import select, func

from app.database.connection import SessionLocal

# Import all models to register SQLAlchemy relationships
from app.models.user import User
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.doctor_schedule import DoctorSchedule
from app.models.appointment import Appointment
from app.models.queue_token import QueueToken


def generate_queue_token():

    db = SessionLocal()

    try:

        # Find the appointment
        appointment = db.scalar(
            select(Appointment).where(
                Appointment.appointment_date == date(2026, 12, 2),
                Appointment.start_time == time(9, 0),
                Appointment.status.in_(["pending", "confirmed"])
            )
        )

        if not appointment:

            print("No eligible appointment found.")

            return

        # Check whether a token already exists
        existing_token = db.scalar(
            select(QueueToken).where(
                QueueToken.appointment_id == appointment.id
            )
        )

        if existing_token:

            print(
                "Token already exists:",
                existing_token.token_number
            )

            return

        # Find the highest token number for this doctor and date
        highest_token = db.scalar(
            select(func.max(QueueToken.token_number)).where(
                QueueToken.doctor_id == appointment.doctor_id,
                QueueToken.queue_date == appointment.appointment_date
            )
        )

        # Generate next token number
        next_token = (highest_token or 0) + 1

        # Create queue token
        new_token = QueueToken(

            appointment_id=appointment.id,

            doctor_id=appointment.doctor_id,

            queue_date=appointment.appointment_date,

            token_number=next_token,

            status="waiting"

        )

        db.add(new_token)

        db.commit()

        db.refresh(new_token)

        print("\nQueue token generated successfully!")

        print("Appointment ID:", new_token.appointment_id)

        print("Token Number:", new_token.token_number)

        print("Queue Status:", new_token.status)

    except Exception as error:

        db.rollback()

        print("Queue token generation failed:", error)

    finally:

        db.close()


if __name__ == "__main__":

    generate_queue_token()