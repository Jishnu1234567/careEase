from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.doctor_schedule import DoctorSchedule


def create_appointment(
    db: Session,
    patient_id: int,
    doctor_id: int,
    appointment_date,
    start_time,
    reason=None
):

    try:

        # 1. Lock the doctor record.
        # This helps serialize booking requests for the same doctor.

        doctor = db.execute(
            select(Doctor)
            .where(Doctor.id == doctor_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not doctor or not doctor.is_active:
            raise ValueError("Doctor not found or inactive.")

        # 2. Verify patient

        patient = db.get(Patient, patient_id)

        if not patient:
            raise ValueError("Patient not found.")

        # 3. Find the doctor's schedule for the requested day

        day_of_week = appointment_date.weekday()

        schedule = db.execute(
            select(DoctorSchedule).where(
                DoctorSchedule.doctor_id == doctor_id,
                DoctorSchedule.day_of_week == day_of_week,
                DoctorSchedule.is_active == True
            )
        ).scalars().all()

        if not schedule:
            raise ValueError(
                "Doctor is not available on this day."
            )

        # 4. Find a schedule that contains the requested slot

        selected_schedule = None

        for item in schedule:

            if (
                item.start_time <= start_time
                and start_time < item.end_time
            ):
                selected_schedule = item
                break

        if not selected_schedule:
            raise ValueError(
                "Requested time is outside doctor's schedule."
            )

        # 5. Calculate appointment end time

        end_time = (
            __import__("datetime").datetime.combine(
                appointment_date,
                start_time
            )
            + timedelta(
                minutes=selected_schedule.slot_duration_minutes
            )
        ).time()

        if end_time > selected_schedule.end_time:
            raise ValueError(
                "Appointment exceeds doctor's working hours."
            )

        # 6. Check whether requested time matches a valid slot

        elapsed_minutes = (
            start_time.hour * 60 + start_time.minute
            - (
                selected_schedule.start_time.hour * 60
                + selected_schedule.start_time.minute
            )
        )

        if elapsed_minutes % selected_schedule.slot_duration_minutes != 0:
            raise ValueError(
                "Requested time does not match an available slot."
            )

        # 7. Check overlapping appointments

        existing_appointment = db.execute(
            select(Appointment).where(
                Appointment.doctor_id == doctor_id,
                Appointment.appointment_date == appointment_date,
                Appointment.status.in_(
                    ["pending", "confirmed"]
                ),
                Appointment.start_time < end_time,
                Appointment.end_time > start_time
            )
        ).scalar_one_or_none()

        if existing_appointment:
            raise ValueError(
                "This appointment slot is already booked."
            )

        # 8. Create appointment

        appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            appointment_date=appointment_date,
            start_time=start_time,
            end_time=end_time,
            status="pending",
            reason=reason
        )

        db.add(appointment)

        db.commit()

        db.refresh(appointment)

        return appointment

    except Exception:

        db.rollback()
        raise


def get_patient_appointments(
    db: Session,
    patient_id: int
):

    return db.execute(
        select(Appointment)
        .where(Appointment.patient_id == patient_id)
        .order_by(
            Appointment.appointment_date.desc(),
            Appointment.start_time.desc()
        )
    ).scalars().all()


def cancel_appointment(
    db: Session,
    appointment_id: int,
    cancellation_reason=None
):

    try:

        appointment = db.execute(
            select(Appointment)
            .where(Appointment.id == appointment_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not appointment:
            raise ValueError("Appointment not found.")

        if appointment.status not in ["pending", "confirmed"]:
            raise ValueError(
                "This appointment cannot be cancelled."
            )

        appointment.status = "cancelled"

        appointment.cancellation_reason = cancellation_reason

        db.commit()

        db.refresh(appointment)

        return appointment

    except Exception:

        db.rollback()
        raise