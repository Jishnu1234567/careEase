from decimal import Decimal

from sqlalchemy import select

from app.database.connection import SessionLocal

from app.models.user import User
from app.models.doctor import Doctor
from app.models.department import Department


def create_sample_doctor():

    db = SessionLocal()

    try:

        # Check whether doctor account already exists
        existing_user = db.scalar(
            select(User).where(
                User.email == "doctor@example.com"
            )
        )

        if existing_user:

            print("Doctor account already exists.")

            return

        # Find the Cardiology department
        department = db.scalar(
            select(Department).where(
                Department.name == "Cardiology"
            )
        )

        if not department:

            print("Cardiology department not found.")

            return

        # Create doctor user account
        new_user = User(
            full_name="Dr. Rahul Menon",
            email="doctor@example.com",
            phone="9876543211",
            password_hash="TEMPORARY_TEST_HASH",
            role="doctor"
        )

        db.add(new_user)

        # Generate user ID
        db.flush()

        # Create doctor professional profile
        new_doctor = Doctor(

            user_id=new_user.id,

            department_id=department.id,

            qualification="MBBS, MD",

            specialization="Cardiology",

            medical_registration_number="KERALA-DOC-001",

            experience_years=8,

            consultation_fee=Decimal("500.00"),

            bio="Experienced cardiology specialist."

        )

        db.add(new_doctor)

        # Save both records
        db.commit()

        print("\nDoctor registered successfully!")

        print("User ID:", new_user.id)

        print("Doctor ID:", new_doctor.id)

        print("Department:", department.name)

    except Exception as error:

        db.rollback()

        print("Doctor registration failed:", error)

    finally:

        db.close()


if __name__ == "__main__":

    create_sample_doctor()