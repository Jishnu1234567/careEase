from datetime import date, time

from sqlalchemy import select

from app.database.connection import SessionLocal

from app.models.user import User
from app.models.department import Department
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.doctor_schedule import DoctorSchedule
from app.models.appointment import Appointment


def create_appointment():

    db = SessionLocal()

    try:

        # --------------------------------
        # 1. Find Patient
        # --------------------------------

        patient = db.scalar(
            select(Patient)
            .join(User, Patient.user_id == User.id)
            .where(User.email == "patient@example.com")
        )

        if not patient:

            print("Patient not found.")

            return

        # --------------------------------
        # 2. Find Doctor
        # --------------------------------

        doctor = db.scalar(
            select(Doctor)
            .join(User, Doctor.user_id == User.id)
            .where(User.email == "doctor@example.com")
        )

        if not doctor:

            print("Doctor not found.")

            return

        # --------------------------------
        # 3. Appointment Details
        # --------------------------------

        appointment_date = date(2026, 12, 2)

        start_time = time(9, 0)

        end_time = time(9, 20)

        # --------------------------------
        # 4. Check Doctor Availability
        # --------------------------------

        day_of_week = appointment_date.weekday()

        schedule = db.scalar(
            select(DoctorSchedule).where(
                DoctorSchedule.doctor_id == doctor.id,
                DoctorSchedule.day_of_week == day_of_week,
                DoctorSchedule.is_active == True
            )
        )

        if not schedule:

            print("Doctor is not available on this day.")

            return

        if not (
            schedule.start_time <= start_time
            and end_time <= schedule.end_time
        ):

            print("Requested time is outside doctor's schedule.")

            return

        # --------------------------------
        # 5. Validate Slot Duration
        # --------------------------------

        requested_minutes = (
            end_time.hour * 60 + end_time.minute
        ) - (
            start_time.hour * 60 + start_time.minute
        )

        if requested_minutes != schedule.slot_duration_minutes:

            print("Invalid appointment slot duration.")

            return

        schedule_start_minutes = (
            schedule.start_time.hour * 60
            + schedule.start_time.minute
        )

        requested_start_minutes = (
            start_time.hour * 60
            + start_time.minute
        )

        if (
            requested_start_minutes - schedule_start_minutes
        ) % schedule.slot_duration_minutes != 0:

            print("Requested time is not a valid appointment slot.")

            return

        # --------------------------------
        # 6. Check Existing Appointment
        # --------------------------------

        existing_appointment = db.scalar(
            select(Appointment).where(
                Appointment.doctor_id == doctor.id,
                Appointment.appointment_date == appointment_date,
                Appointment.status.in_(["pending", "confirmed"]),
                Appointment.start_time < end_time,
                Appointment.end_time > start_time
            )
        )

        if existing_appointment:

            print("This appointment slot is already booked.")

            return

        # --------------------------------
        # 7. Create Appointment
        # --------------------------------

        new_appointment = Appointment(

            patient_id=patient.id,

            doctor_id=doctor.id,

            appointment_date=appointment_date,

            start_time=start_time,

            end_time=end_time,

            status="pending",

            reason="Regular health consultation"

        )

        db.add(new_appointment)

        db.commit()

        db.refresh(new_appointment)

        print("\nAppointment created successfully!")

        print("Appointment ID:", new_appointment.id)

        print("Patient:", patient.user.full_name)

        print("Doctor:", doctor.user.full_name)

        print("Date:", new_appointment.appointment_date)

        print("Time:", new_appointment.start_time)

        print("Status:", new_appointment.status)

    except Exception as error:

        db.rollback()

        print("Appointment creation failed:", error)

    finally:

        db.close()


if __name__ == "__main__":

    create_appointment()