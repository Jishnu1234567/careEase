from datetime import date

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models.user import User
from app.models.patient import Patient


def create_sample_patient():

    db = SessionLocal()

    try:

        # Check whether the account already exists
        existing_user = db.scalar(
            select(User).where(
                User.email == "patient@example.com"
            )
        )

        if existing_user:

            print("Patient account already exists.")

            return

        # Create user account
        new_user = User(
            full_name="Arun Kumar",
            email="patient@example.com",
            phone="9876543210",

            # Temporary test value only.
            # Real registration must use a secure password hash.
            password_hash="TEMPORARY_TEST_HASH",

            role="patient"
        )

        db.add(new_user)

        # Save user first to generate its database ID
        db.flush()

        # Create patient profile
        new_patient = Patient(
            user_id=new_user.id,
            date_of_birth=date(2000, 5, 15),
            gender="Male",
            blood_group="O+",
            address="Aluva, Ernakulam",
            emergency_contact_name="Ravi Kumar",
            emergency_contact_phone="9876501234"
        )

        db.add(new_patient)

        # Save both records
        db.commit()

        print("Patient registered successfully!")
        print("User ID:", new_user.id)
        print("Patient ID:", new_patient.id)

    except Exception as error:

        db.rollback()

        print("Registration failed:", error)

    finally:

        db.close()


if __name__ == "__main__":

    create_sample_patient()