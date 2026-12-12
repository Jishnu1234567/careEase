from datetime import date
from types import SimpleNamespace

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.doctor_schedule import DoctorSchedule


ACTIVE_APPOINTMENT_STATUSES = ("pending", "confirmed")


def _lock_doctor(db: Session, doctor_id: int) -> Doctor:
    doctor = db.execute(
        select(Doctor).where(Doctor.id == doctor_id).with_for_update()
    ).scalar_one_or_none()
    if doctor is None:
        raise ValueError("Doctor not found.")
    return doctor


def _validate_schedule_values(day_of_week, start_time, end_time, duration):
    if not 0 <= day_of_week <= 6:
        raise ValueError("day_of_week must be between 0 (Monday) and 6 (Sunday).")
    if end_time <= start_time:
        raise ValueError("end_time must be later than start_time.")
    if duration <= 0:
        raise ValueError("slot_duration_minutes must be greater than zero.")


def _ensure_no_overlap(
    db: Session,
    doctor_id: int,
    day_of_week: int,
    start_time,
    end_time,
    exclude_schedule_id: int | None = None,
):
    statement = select(DoctorSchedule).where(
        DoctorSchedule.doctor_id == doctor_id,
        DoctorSchedule.day_of_week == day_of_week,
        DoctorSchedule.is_active.is_(True),
        DoctorSchedule.start_time < end_time,
        DoctorSchedule.end_time > start_time,
    )
    if exclude_schedule_id is not None:
        statement = statement.where(DoctorSchedule.id != exclude_schedule_id)
    if db.execute(statement).scalars().first() is not None:
        raise ValueError("Schedule overlaps another active schedule for this doctor.")


def _fits_schedule(appointment: Appointment, schedule) -> bool:
    if (
        not schedule.is_active
        or schedule.day_of_week != appointment.appointment_date.weekday()
        or schedule.start_time > appointment.start_time
        or schedule.end_time < appointment.end_time
    ):
        return False
    schedule_start = schedule.start_time.hour * 60 + schedule.start_time.minute
    appointment_start = appointment.start_time.hour * 60 + appointment.start_time.minute
    return (
        appointment_start >= schedule_start
        and (appointment_start - schedule_start) % schedule.slot_duration_minutes == 0
    )


def _ensure_existing_appointments_remain_scheduled(
    db: Session,
    doctor_id: int,
    affected_day: int,
    changed_schedule_id: int,
    candidate: dict,
):
    appointments = db.execute(
        select(Appointment).where(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date >= date.today(),
            Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
        )
    ).scalars().all()
    affected = [
        item for item in appointments
        if item.appointment_date.weekday() == affected_day
    ]
    if not affected:
        return

    schedules = db.execute(
        select(DoctorSchedule).where(
            DoctorSchedule.doctor_id == doctor_id,
            DoctorSchedule.is_active.is_(True),
        )
    ).scalars().all()
    replacement = SimpleNamespace(id=changed_schedule_id, **candidate)
    resulting = []
    replacement_added = False
    for item in schedules:
        if item.id == changed_schedule_id:
            replacement_added = True
            if replacement.is_active:
                resulting.append(replacement)
        else:
            resulting.append(item)
    if not replacement_added and replacement.is_active:
        resulting.append(replacement)

    for appointment in affected:
        if not any(_fits_schedule(appointment, item) for item in resulting):
            raise ValueError(
                "Schedule change would invalidate an existing upcoming appointment."
            )


def get_doctor_schedules(db: Session, doctor_id: int, active_only: bool = True):
    if db.get(Doctor, doctor_id) is None:
        raise ValueError("Doctor not found.")
    statement = select(DoctorSchedule).where(DoctorSchedule.doctor_id == doctor_id)
    if active_only:
        statement = statement.where(DoctorSchedule.is_active.is_(True))
    return db.execute(statement.order_by(
        DoctorSchedule.day_of_week,
        DoctorSchedule.start_time,
        DoctorSchedule.id,
    )).scalars().all()


def get_doctor_schedule_by_id(db: Session, schedule_id: int):
    schedule = db.get(DoctorSchedule, schedule_id)
    if schedule is None:
        raise ValueError("Doctor schedule not found.")
    return schedule


def create_doctor_schedule(db: Session, doctor_id: int, schedule_data: dict):
    try:
        doctor = _lock_doctor(db, doctor_id)
        if not doctor.is_active:
            raise ValueError("Cannot create a schedule for an inactive doctor.")
        values = {
            "day_of_week": schedule_data["day_of_week"],
            "start_time": schedule_data["start_time"],
            "end_time": schedule_data["end_time"],
            "slot_duration_minutes": schedule_data["slot_duration_minutes"],
            "is_active": True,
        }
        _validate_schedule_values(
            values["day_of_week"], values["start_time"],
            values["end_time"], values["slot_duration_minutes"],
        )
        _ensure_no_overlap(
            db, doctor_id, values["day_of_week"],
            values["start_time"], values["end_time"],
        )
        schedule = DoctorSchedule(doctor_id=doctor_id, **values)
        db.add(schedule)
        db.commit()
        db.refresh(schedule)
        return schedule
    except IntegrityError as error:
        db.rollback()
        raise ValueError("Schedule conflicts with an existing database constraint.") from error
    except Exception:
        db.rollback()
        raise


def update_doctor_schedule(db: Session, schedule_id: int, update_data: dict):
    try:
        schedule = db.execute(
            select(DoctorSchedule)
            .where(DoctorSchedule.id == schedule_id)
            .with_for_update()
        ).scalar_one_or_none()
        if schedule is None:
            raise ValueError("Doctor schedule not found.")
        doctor = _lock_doctor(db, schedule.doctor_id)
        candidate = {
            "day_of_week": schedule.day_of_week,
            "start_time": schedule.start_time,
            "end_time": schedule.end_time,
            "slot_duration_minutes": schedule.slot_duration_minutes,
            "is_active": schedule.is_active,
        }
        candidate.update({key: value for key, value in update_data.items() if value is not None})
        _validate_schedule_values(
            candidate["day_of_week"], candidate["start_time"],
            candidate["end_time"], candidate["slot_duration_minutes"],
        )
        if candidate["is_active"] and not doctor.is_active:
            raise ValueError("Cannot activate a schedule for an inactive doctor.")
        if candidate["is_active"]:
            _ensure_no_overlap(
                db, schedule.doctor_id, candidate["day_of_week"],
                candidate["start_time"], candidate["end_time"],
                exclude_schedule_id=schedule.id,
            )
        if schedule.is_active or candidate["is_active"]:
            _ensure_existing_appointments_remain_scheduled(
                db, schedule.doctor_id, schedule.day_of_week, schedule.id, candidate,
            )
        for field, value in candidate.items():
            setattr(schedule, field, value)
        db.commit()
        db.refresh(schedule)
        return schedule
    except IntegrityError as error:
        db.rollback()
        raise ValueError("Schedule conflicts with an existing database constraint.") from error
    except Exception:
        db.rollback()
        raise


def update_doctor_schedule_status(db: Session, schedule_id: int, is_active: bool):
    return update_doctor_schedule(db, schedule_id, {"is_active": is_active})
