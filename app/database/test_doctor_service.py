import app.models

from app.database.connection import SessionLocal

from app.services.doctor_service import (
    get_all_doctors,
    get_doctors_by_department,
    search_doctors,
    get_doctor_by_id,
    get_doctor_schedule
)


def test_doctor_service():

    db = SessionLocal()

    try:
        # 1. Get all active doctors
        print("\n========== ALL DOCTORS ==========")

        doctors = get_all_doctors(db)

        for doctor in doctors:
            print(
                f"ID: {doctor.id} | "
                f"Name: {doctor.user.full_name} | "
                f"Department: {doctor.department.name}"
            )

        # 2. Get doctors by department
        print("\n========== DOCTORS BY DEPARTMENT ==========")

        department_id = 1

        department_doctors = get_doctors_by_department(
            db, department_id
        )

        for doctor in department_doctors:
            print(
                f"Name: {doctor.user.full_name} | "
                f"Specialization: {doctor.specialization}"
            )

        # 3. Search doctors
        print("\n========== SEARCH DOCTORS ==========")

        search_results = search_doctors(db, "Rahul")

        for doctor in search_results:
            print(
                f"Name: {doctor.user.full_name} | "
                f"Specialization: {doctor.specialization}"
            )

        # 4. Get doctor by ID
        print("\n========== DOCTOR DETAILS ==========")

        doctor = get_doctor_by_id(db, 1)

        if doctor:
            print(f"Doctor ID: {doctor.id}")
            print(f"Name: {doctor.user.full_name}")
            print(f"Department: {doctor.department.name}")
            print(f"Qualification: {doctor.qualification}")
            print(f"Experience: {doctor.experience_years} years")
            print(f"Consultation Fee: {doctor.consultation_fee}")
        else:
            print("Doctor not found.")

        # 5. Get doctor schedule
        print("\n========== DOCTOR SCHEDULE ==========")

        schedules = get_doctor_schedule(db, 1)

        day_names = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday"
        ]

        for schedule in schedules:
            print(
                f"{day_names[schedule.day_of_week]}: "
                f"{schedule.start_time} - {schedule.end_time} | "
                f"Slot Duration: {schedule.slot_duration_minutes} minutes"
            )

        print("\nDoctor service test completed!")

    except Exception as error:
        db.rollback()
        print(f"\nDoctor service test failed: {error}")

    finally:
        db.close()


if __name__ == "__main__":
    test_doctor_service()