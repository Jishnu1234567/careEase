from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.doctor_schedule import DoctorSchedule
from app.models.patient import Patient
from app.models.queue_token import QueueToken
from app.models.user import User


ACTIVE_APPOINTMENT_STATUSES = ("pending", "confirmed")


def _validate_appointment_datetime(appointment_date: date, start_time: time | None = None):
    today = date.today()
    if appointment_date < today:
        raise ValueError("Appointments cannot be booked in the past.")
    if appointment_date == today and start_time is not None:
        current_time = datetime.now().time().replace(second=0, microsecond=0)
        if start_time <= current_time:
            raise ValueError("Appointment time must be in the future.")


def _get_doctor_schedule_and_end_time(
    db: Session,
    doctor_id: int,
    appointment_date: date,
    start_time: time,
):
    schedules = db.execute(
        select(DoctorSchedule)
        .where(
            DoctorSchedule.doctor_id == doctor_id,
            DoctorSchedule.day_of_week == appointment_date.weekday(),
            DoctorSchedule.is_active.is_(True),
        )
        .order_by(DoctorSchedule.start_time)
    ).scalars().all()
    if not schedules:
        raise ValueError("Doctor is not available on this day.")

    for schedule in schedules:
        if not (schedule.start_time <= start_time < schedule.end_time):
            continue
        start_minutes = start_time.hour * 60 + start_time.minute
        schedule_start = schedule.start_time.hour * 60 + schedule.start_time.minute
        if start_time.second or start_time.microsecond:
            raise ValueError("Appointment times must use whole-minute slots.")
        if (start_minutes - schedule_start) % schedule.slot_duration_minutes != 0:
            raise ValueError("Requested time does not match an available slot.")

        end_datetime = datetime.combine(appointment_date, start_time) + timedelta(
            minutes=schedule.slot_duration_minutes
        )
        end_time = end_datetime.time()
        if end_datetime.date() != appointment_date or end_time > schedule.end_time:
            raise ValueError("Appointment exceeds doctor's working hours.")
        return schedule, end_time

    raise ValueError("Requested time is outside doctor's schedule.")


def _ensure_no_conflicting_appointment(
    db: Session,
    doctor_id: int,
    appointment_date: date,
    start_time: time,
    end_time: time,
    exclude_appointment_id: int | None = None,
):
    statement = select(Appointment.id).where(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == appointment_date,
        Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
        Appointment.start_time < end_time,
        Appointment.end_time > start_time,
    )
    if exclude_appointment_id is not None:
        statement = statement.where(Appointment.id != exclude_appointment_id)
    if db.execute(statement).first() is not None:
        raise ValueError("This appointment slot is already booked.")


def get_available_slots(db: Session, doctor_id: int, appointment_date: date):
    _validate_appointment_datetime(appointment_date)
    doctor = db.get(Doctor, doctor_id)
    if doctor is None or not doctor.is_active:
        raise ValueError("Doctor not found or inactive.")

    schedules = db.execute(
        select(DoctorSchedule)
        .where(
            DoctorSchedule.doctor_id == doctor_id,
            DoctorSchedule.day_of_week == appointment_date.weekday(),
            DoctorSchedule.is_active.is_(True),
        )
        .order_by(DoctorSchedule.start_time)
    ).scalars().all()
    if not schedules:
        return []

    booked = db.execute(
        select(Appointment.start_time, Appointment.end_time).where(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == appointment_date,
            Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
        )
    ).all()

    now = datetime.now()
    available = []
    for schedule in schedules:
        cursor = datetime.combine(appointment_date, schedule.start_time)
        schedule_end = datetime.combine(appointment_date, schedule.end_time)
        duration = timedelta(minutes=schedule.slot_duration_minutes)
        while cursor + duration <= schedule_end:
            slot_end = cursor + duration
            if appointment_date != now.date() or cursor > now:
                overlaps = any(
                    booked_start < slot_end.time() and booked_end > cursor.time()
                    for booked_start, booked_end in booked
                )
                if not overlaps:
                    available.append({"start_time": cursor.time(), "end_time": slot_end.time()})
            cursor += duration
    return available


def create_appointment(
    db: Session,
    patient_id: int,
    doctor_id: int,
    appointment_date: date,
    start_time: time,
    reason: str | None = None,
):
    try:
        _validate_appointment_datetime(appointment_date, start_time)
        doctor = db.execute(
            select(Doctor).where(Doctor.id == doctor_id).with_for_update()
        ).scalar_one_or_none()
        if doctor is None or not doctor.is_active:
            raise ValueError("Doctor not found or inactive.")

        patient = db.get(Patient, patient_id)
        if patient is None:
            raise ValueError("Patient not found.")
        patient_user = db.get(User, patient.user_id)
        if patient_user is None or not patient_user.is_active:
            raise ValueError("Patient account is inactive.")

        _, end_time = _get_doctor_schedule_and_end_time(
            db, doctor_id, appointment_date, start_time
        )
        _ensure_no_conflicting_appointment(
            db, doctor_id, appointment_date, start_time, end_time
        )

        appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            appointment_date=appointment_date,
            start_time=start_time,
            end_time=end_time,
            status="pending",
            reason=reason,
        )
        db.add(appointment)
        db.commit()
        db.refresh(appointment)
        return appointment
    except Exception:
        db.rollback()
        raise


def get_appointment_by_id(db: Session, appointment_id: int):
    return db.execute(
        select(Appointment)
        .options(joinedload(Appointment.patient), joinedload(Appointment.doctor))
        .where(Appointment.id == appointment_id)
    ).scalar_one_or_none()


def get_patient_appointments(
    db: Session,
    patient_id: int,
    limit: int = 50,
    offset: int = 0,
):
    return db.execute(
        select(Appointment)
        .where(Appointment.patient_id == patient_id)
        .order_by(Appointment.appointment_date.desc(), Appointment.start_time.desc())
        .limit(limit)
        .offset(offset)
    ).scalars().all()


def get_doctor_appointments(
    db: Session,
    doctor_id: int,
    limit: int = 50,
    offset: int = 0,
):
    return db.execute(
        select(Appointment)
        .where(Appointment.doctor_id == doctor_id)
        .order_by(Appointment.appointment_date, Appointment.start_time)
        .limit(limit)
        .offset(offset)
    ).scalars().all()


def get_all_appointments(db: Session, limit: int = 50, offset: int = 0):
    return db.execute(
        select(Appointment)
        .order_by(Appointment.appointment_date, Appointment.start_time)
        .limit(limit)
        .offset(offset)
    ).scalars().all()


def reschedule_appointment(
    db: Session,
    appointment_id: int,
    appointment_date: date,
    start_time: time,
):
    try:
        _validate_appointment_datetime(appointment_date, start_time)
        appointment = db.execute(
            select(Appointment)
            .where(Appointment.id == appointment_id)
            .with_for_update()
        ).scalar_one_or_none()
        if appointment is None:
            raise ValueError("Appointment not found.")
        if appointment.status not in ACTIVE_APPOINTMENT_STATUSES:
            raise ValueError("This appointment cannot be rescheduled.")
        token = db.execute(
            select(QueueToken)
            .where(QueueToken.appointment_id == appointment.id)
            .with_for_update()
        ).scalar_one_or_none()
        if token is not None:
            raise ValueError("An appointment cannot be rescheduled after a queue token is issued.")

        doctor = db.execute(
            select(Doctor)
            .where(Doctor.id == appointment.doctor_id)
            .with_for_update()
        ).scalar_one_or_none()
        if doctor is None or not doctor.is_active:
            raise ValueError("Doctor not found or inactive.")

        _, end_time = _get_doctor_schedule_and_end_time(
            db, appointment.doctor_id, appointment_date, start_time
        )
        _ensure_no_conflicting_appointment(
            db,
            appointment.doctor_id,
            appointment_date,
            start_time,
            end_time,
            exclude_appointment_id=appointment.id,
        )
        appointment.appointment_date = appointment_date
        appointment.start_time = start_time
        appointment.end_time = end_time
        db.commit()
        db.refresh(appointment)
        return appointment
    except Exception:
        db.rollback()
        raise


def cancel_appointment(
    db: Session,
    appointment_id: int,
    cancellation_reason: str | None = None,
):
    try:
        appointment = db.execute(
            select(Appointment)
            .where(Appointment.id == appointment_id)
            .with_for_update()
        ).scalar_one_or_none()
        if appointment is None:
            raise ValueError("Appointment not found.")
        if appointment.status not in ACTIVE_APPOINTMENT_STATUSES:
            raise ValueError("This appointment cannot be cancelled.")

        token = db.execute(
            select(QueueToken)
            .where(QueueToken.appointment_id == appointment.id)
            .with_for_update()
        ).scalar_one_or_none()
        if token is not None and token.status == "in_consultation":
            raise ValueError("An appointment cannot be cancelled during a consultation.")

        appointment.status = "cancelled"
        appointment.cancellation_reason = cancellation_reason
        if token is not None and token.status in {"waiting", "called", "skipped"}:
            token.status = "cancelled"
        db.commit()
        db.refresh(appointment)
        return appointment
    except Exception:
        db.rollback()
        raise
