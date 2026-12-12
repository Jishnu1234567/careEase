import app.models
from datetime import date, time

from app.database.connection import SessionLocal

from app.services.appointment_service import (
    create_appointment,
    get_patient_appointments,
    cancel_appointment
)


def test_appointment_service():

    db = SessionLocal()

    try:

        # Create appointment

        appointment = create_appointment(
            db=db,
            patient_id=1,
            doctor_id=1,
            appointment_date=date(2026, 12, 2),
            start_time=time(9, 20),
            reason="General consultation"
        )

        print("\nAppointment created successfully!")

        print("Appointment ID:", appointment.id)
        print("Patient ID:", appointment.patient_id)
        print("Doctor ID:", appointment.doctor_id)
        print("Date:", appointment.appointment_date)
        print("Start:", appointment.start_time)
        print("End:", appointment.end_time)
        print("Status:", appointment.status)

        # Retrieve patient appointments

        appointments = get_patient_appointments(
            db=db,
            patient_id=1
        )

        print("\nPatient Appointment History:")

        for item in appointments:

            print(
                f"ID: {item.id} | "
                f"Date: {item.appointment_date} | "
                f"Time: {item.start_time} | "
                f"Status: {item.status}"
            )

        # Cancel the newly created appointment

        cancelled = cancel_appointment(
            db=db,
            appointment_id=appointment.id,
            cancellation_reason="Test cancellation"
        )

        print("\nCancellation successful!")
        print("Updated Status:", cancelled.status)

    except Exception as error:

        print("\nAppointment service test failed:", error)

    finally:

        db.close()


if __name__ == "__main__":
    test_appointment_service()