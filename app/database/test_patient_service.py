import app.models

from app.database.connection import SessionLocal

from app.services.patient_service import (
    create_patient_profile,
    get_patient_by_id,
    get_patient_by_user_id,
    update_patient_profile,
    patient_exists
)


def test_patient_service():

    db = SessionLocal()

    try:
        # 1. Retrieve patient by ID
        print("\n========== PATIENT DETAILS ==========")

        patient = get_patient_by_id(db, 1)

        if patient:
            print(f"Patient ID: {patient.id}")
            print(f"User ID: {patient.user_id}")
            print(f"Name: {patient.user.full_name}")
            print(f"Email: {patient.user.email}")
            print(f"Phone: {patient.user.phone}")
        else:
            print("Patient not found.")

        # 2. Retrieve patient using User ID
        print("\n========== PATIENT BY USER ID ==========")

        patient = get_patient_by_user_id(db, 1)

        if patient:
            print(f"Patient ID: {patient.id}")
            print(f"User ID: {patient.user_id}")
            print(f"Name: {patient.user.full_name}")
        else:
            print("Patient not found.")

        # 3. Check patient existence
        print("\n========== PATIENT EXISTENCE ==========")

        exists = patient_exists(db, 1)

        print(f"Patient exists: {exists}")

        # 4. Update patient profile
        print("\n========== UPDATE PATIENT PROFILE ==========")

        updated_patient = update_patient_profile(
            db=db,
            patient_id=1,
            address="Aluva, Ernakulam",
            emergency_contact_name="Test Emergency Contact",
            emergency_contact_phone="9876543210"
        )

        print("Patient profile updated successfully!")
        print(f"Address: {updated_patient.address}")
        print(
            f"Emergency Contact: "
            f"{updated_patient.emergency_contact_name}"
        )
        print(
            f"Emergency Phone: "
            f"{updated_patient.emergency_contact_phone}"
        )

        # 5. Test duplicate profile prevention
        print("\n========== DUPLICATE PROFILE CHECK ==========")

        try:
            create_patient_profile(
                db=db,
                user_id=1
            )

        except ValueError as error:
            print(f"Expected validation result: {error}")

        print("\nPatient service test completed!")

    except Exception as error:
        db.rollback()
        print(f"\nPatient service test failed: {error}")

    finally:
        db.close()


if __name__ == "__main__":
    test_patient_service()