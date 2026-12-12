import app.models

from datetime import datetime

from app.database.connection import SessionLocal

from app.services.auth_service import (
    register_patient,
    get_user_by_email,
    email_exists,
    authenticate_user,
    login_user
)

from app.services.patient_service import get_patient_by_user_id


def test_auth_service():

    db = SessionLocal()

    try:
        # Generate a unique email for every test run
        test_email = (
            f"auth_test_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
            "@example.com"
        )

        test_password = "CareEaseTest@123"

        # 1. Register a new patient
        print("\n========== PATIENT REGISTRATION ==========")

        user = register_patient(
            db=db,
            full_name="Test Patient",
            email=test_email,
            phone="9000000001",
            password=test_password
        )

        print("Registration successful!")
        print(f"User ID: {user.id}")
        print(f"Name: {user.full_name}")
        print(f"Email: {user.email}")
        print(f"Role: {user.role}")

        # 2. Check email existence
        print("\n========== EMAIL EXISTENCE CHECK ==========")

        exists = email_exists(db, test_email)

        print(f"Email exists: {exists}")

        # 3. Retrieve user by email
        print("\n========== USER LOOKUP ==========")

        retrieved_user = get_user_by_email(db, test_email)

        if retrieved_user:
            print(f"User found: {retrieved_user.full_name}")
            print(f"User ID: {retrieved_user.id}")

        # 4. Verify patient profile creation
        print("\n========== PATIENT PROFILE ==========")

        patient = get_patient_by_user_id(db, user.id)

        if patient:
            print("Patient profile created successfully!")
            print(f"Patient ID: {patient.id}")
            print(f"Linked User ID: {patient.user_id}")
        else:
            print("Patient profile not found!")

        # 5. Test correct login credentials
        print("\n========== CORRECT LOGIN ==========")

        authenticated_user = authenticate_user(
            db,
            test_email,
            test_password
        )

        if authenticated_user:
            print("Login authentication successful!")
            print(f"Welcome, {authenticated_user.full_name}")
        else:
            print("Login authentication failed!")

        # 6. Test incorrect password
        print("\n========== INCORRECT PASSWORD ==========")

        wrong_login = authenticate_user(
            db,
            test_email,
            "WrongPassword123"
        )

        print(f"Wrong password accepted: {wrong_login is not None}")

        # 7. Test JWT login
        print("\n========== JWT LOGIN ==========")

        login_result = login_user(
            db,
            test_email,
            test_password
        )

        if login_result:
            print("JWT login successful!")
            print(f"Token Type: {login_result['token_type']}")
            print(f"User ID: {login_result['user_id']}")
            print(f"Role: {login_result['role']}")
            print("Access Token: Generated successfully")
        else:
            print("JWT login failed!")

        # 8. Test duplicate registration
        print("\n========== DUPLICATE REGISTRATION ==========")

        try:
            register_patient(
                db=db,
                full_name="Duplicate Patient",
                email=test_email,
                phone="9000000002",
                password=test_password
            )

        except ValueError as error:
            print(f"Expected validation result: {error}")

        print("\nAuthentication service test completed!")

    except Exception as error:
        db.rollback()
        print(f"\nAuthentication service test failed: {error}")

    finally:
        db.close()


if __name__ == "__main__":
    test_auth_service()