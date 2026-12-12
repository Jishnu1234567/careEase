from datetime import time

from sqlalchemy import select

from app.database.connection import SessionLocal

from app.models.user import User
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.doctor_schedule import DoctorSchedule


def create_doctor_schedule():

    db = SessionLocal()

    try:

        # Find the doctor using their email
        doctor = db.scalar(
            select(Doctor)
            .join(User, Doctor.user_id == User.id)
            .where(User.email == "doctor@example.com")
        )

        if not doctor:

            print("Doctor not found.")

            return

        # Monday to Friday
        working_days = range(0, 5)

        for day in working_days:

            # Check whether schedule already exists
            existing_schedule = db.scalar(
                select(DoctorSchedule).where(
                    DoctorSchedule.doctor_id == doctor.id,
                    DoctorSchedule.day_of_week == day,
                    DoctorSchedule.start_time == time(9, 0)
                )
            )

            if existing_schedule:

                print(f"Schedule already exists for day {day}")

                continue

            # Create schedule
            new_schedule = DoctorSchedule(

                doctor_id=doctor.id,

                day_of_week=day,

                start_time=time(9, 0),

                end_time=time(13, 0),

                slot_duration_minutes=20,

                is_active=True

            )

            db.add(new_schedule)

            print(f"Schedule added for day {day}")

        db.commit()

        print("\nDoctor schedules created successfully!")

    except Exception as error:

        db.rollback()

        print("Schedule creation failed:", error)

    finally:

        db.close()


if __name__ == "__main__":

    create_doctor_schedule()