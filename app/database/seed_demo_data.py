"""Create fictional local demo departments, doctors, accounts, and schedules.

Run after ``alembic upgrade head``. New doctor accounts require passwords entered
interactively so this file never contains or prints a reusable credential.
"""

from decimal import Decimal
from getpass import getpass

from sqlalchemy import select

from app.core.security import hash_password
from app.database.connection import SessionLocal
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.doctor_schedule import DoctorSchedule
from app.models.user import User


DEPARTMENTS = (
    ("General Medicine", "Primary care and general adult health consultations."),
    ("Cardiology", "Heart and cardiovascular consultations."),
    ("Pediatrics", "Healthcare consultations for infants, children, and adolescents."),
)

DEMO_DOCTORS = (
    {
        "name": "Dr. Adrian Lee", "email": "demo.adrian.lee@example.com",
        "phone": "+10000000001", "department": "General Medicine",
        "qualification": "MD", "specialization": "Internal Medicine",
        "registration": "DEMO-CARE-001", "experience": 8,
        "fee": Decimal("45.00"),
        "bio": "Fictional CareEase demonstration profile. Not a real clinician.",
        "days": (0, 1, 2, 3, 4), "start": "09:00", "end": "13:00",
    },
    {
        "name": "Dr. Maya Shah", "email": "demo.maya.shah@example.com",
        "phone": "+10000000002", "department": "Cardiology",
        "qualification": "MD, Cardiology", "specialization": "Cardiology",
        "registration": "DEMO-CARE-002", "experience": 11,
        "fee": Decimal("65.00"),
        "bio": "Fictional CareEase demonstration profile. Not a real clinician.",
        "days": (0, 2, 4), "start": "10:00", "end": "14:00",
    },
    {
        "name": "Dr. Noor Ahmed", "email": "demo.noor.ahmed@example.com",
        "phone": "+10000000003", "department": "Pediatrics",
        "qualification": "MD, Pediatrics", "specialization": "Pediatrics",
        "registration": "DEMO-CARE-003", "experience": 7,
        "fee": Decimal("50.00"),
        "bio": "Fictional CareEase demonstration profile. Not a real clinician.",
        "days": (1, 2, 3, 5), "start": "09:30", "end": "13:30",
    },
)


def _new_doctor_password(email: str) -> str:
    while True:
        password = getpass(f"Set a local demo password for {email} (12+ characters): ")
        confirmation = getpass("Confirm demo password: ")
        if len(password) < 12:
            print("Password must contain at least 12 characters. Try again.")
        elif password != confirmation:
            print("Passwords do not match. Try again.")
        else:
            return password


def main():
    db = SessionLocal()
    created_departments = created_doctors = created_schedules = 0
    try:
        department_map = {}
        for name, description in DEPARTMENTS:
            department = db.execute(
                select(Department).where(Department.name.ilike(name))
            ).scalar_one_or_none()
            if department is None:
                department = Department(name=name, description=description, is_active=True)
                db.add(department)
                db.flush()
                created_departments += 1
            department_map[name] = department

        for sample in DEMO_DOCTORS:
            user = db.execute(
                select(User).where(User.email == sample["email"])
            ).scalar_one_or_none()
            if user is None:
                user = User(
                    full_name=sample["name"],
                    email=sample["email"],
                    phone=sample["phone"],
                    password_hash=hash_password(_new_doctor_password(sample["email"])),
                    role="doctor",
                    is_active=True,
                )
                db.add(user)
                db.flush()
            elif user.role != "doctor":
                raise ValueError(
                    f"{sample['email']} already belongs to a non-doctor account; no changes made."
                )

            doctor = db.execute(
                select(Doctor).where(Doctor.user_id == user.id)
            ).scalar_one_or_none()
            if doctor is None:
                doctor = Doctor(
                    user_id=user.id,
                    department_id=department_map[sample["department"]].id,
                    qualification=sample["qualification"],
                    specialization=sample["specialization"],
                    medical_registration_number=sample["registration"],
                    experience_years=sample["experience"],
                    consultation_fee=sample["fee"],
                    bio=sample["bio"],
                    is_active=True,
                )
                db.add(doctor)
                db.flush()
                created_doctors += 1

            from datetime import time

            for weekday in sample["days"]:
                start_time = time.fromisoformat(sample["start"])
                existing = db.execute(
                    select(DoctorSchedule.id).where(
                        DoctorSchedule.doctor_id == doctor.id,
                        DoctorSchedule.day_of_week == weekday,
                        DoctorSchedule.start_time == start_time,
                    )
                ).first()
                if existing is None:
                    db.add(DoctorSchedule(
                        doctor_id=doctor.id,
                        day_of_week=weekday,
                        start_time=start_time,
                        end_time=time.fromisoformat(sample["end"]),
                        slot_duration_minutes=30,
                        is_active=True,
                    ))
                    created_schedules += 1

        db.commit()
        print(
            "Demo data ready: "
            f"{created_departments} departments, {created_doctors} doctor profiles, "
            f"{created_schedules} weekly schedule rows created."
        )
        print("All sample clinicians are fictional and clearly marked as demo profiles.")
        print("Existing departments, accounts, profiles, and schedule rows were preserved.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
