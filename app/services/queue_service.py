from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.doctor_schedule import DoctorSchedule
from app.models.patient import Patient
from app.models.queue_token import QueueToken


ACTIVE_QUEUE_STATUSES = ("waiting", "called", "in_consultation")
ALLOWED_TRANSITIONS = {
    "waiting": {"called", "skipped", "cancelled"},
    "called": {"in_consultation", "skipped", "cancelled"},
    "in_consultation": {"completed"},
    "skipped": {"called", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


def get_queue_token(db: Session, token_id: int):
    return db.get(QueueToken, token_id)


def issue_queue_token(db: Session, appointment_id: int):
    try:
        appointment = db.execute(
            select(Appointment)
            .where(Appointment.id == appointment_id)
            .with_for_update()
        ).scalar_one_or_none()
        if appointment is None:
            raise ValueError("Appointment not found.")
        if appointment.appointment_date != date.today():
            raise ValueError("Queue tokens can only be issued on the appointment date.")
        if appointment.status not in {"pending", "confirmed"}:
            raise ValueError("A queue token cannot be issued for this appointment status.")

        existing = db.execute(
            select(QueueToken).where(QueueToken.appointment_id == appointment_id)
        ).scalar_one_or_none()
        if existing is not None:
            return existing

        doctor = db.execute(
            select(Doctor)
            .where(Doctor.id == appointment.doctor_id)
            .with_for_update()
        ).scalar_one_or_none()
        if doctor is None or not doctor.is_active:
            raise ValueError("Doctor not found or inactive.")

        max_token = db.execute(
            select(func.max(QueueToken.token_number)).where(
                QueueToken.doctor_id == appointment.doctor_id,
                QueueToken.queue_date == appointment.appointment_date,
            )
        ).scalar_one()
        token = QueueToken(
            appointment_id=appointment.id,
            doctor_id=appointment.doctor_id,
            queue_date=appointment.appointment_date,
            token_number=(max_token or 0) + 1,
            status="waiting",
        )
        db.add(token)
        db.commit()
        db.refresh(token)
        return token
    except Exception:
        db.rollback()
        raise


def get_doctor_daily_queue(
    db: Session,
    doctor_id: int,
    queue_date: date,
    limit: int = 200,
):
    return db.execute(
        select(QueueToken)
        .where(
            QueueToken.doctor_id == doctor_id,
            QueueToken.queue_date == queue_date,
        )
        .order_by(QueueToken.token_number)
        .limit(limit)
    ).scalars().all()


def get_patient_daily_tokens(db: Session, patient_id: int, queue_date: date):
    return db.execute(
        select(QueueToken)
        .join(Appointment, QueueToken.appointment_id == Appointment.id)
        .where(
            Appointment.patient_id == patient_id,
            QueueToken.queue_date == queue_date,
        )
        .order_by(QueueToken.issued_at)
    ).scalars().all()


def get_queue_position(db: Session, token_id: int):
    token = get_queue_token(db, token_id)
    if token is None:
        raise ValueError("Queue token not found.")
    ahead = 0
    position = None
    estimated_wait = 0
    if token.status in ACTIVE_QUEUE_STATUSES:
        ahead = db.execute(
            select(func.count(QueueToken.id)).where(
                QueueToken.doctor_id == token.doctor_id,
                QueueToken.queue_date == token.queue_date,
                QueueToken.token_number < token.token_number,
                QueueToken.status.in_(ACTIVE_QUEUE_STATUSES),
            )
        ).scalar_one()
        position = ahead + 1
        duration = db.execute(
            select(func.min(DoctorSchedule.slot_duration_minutes)).where(
                DoctorSchedule.doctor_id == token.doctor_id,
                DoctorSchedule.day_of_week == token.queue_date.weekday(),
                DoctorSchedule.is_active.is_(True),
            )
        ).scalar_one()
        estimated_wait = ahead * (duration or 20)
    return {
        "token_id": token.id,
        "doctor_id": token.doctor_id,
        "queue_date": token.queue_date,
        "token_number": token.token_number,
        "status": token.status,
        "position": position,
        "people_ahead": ahead,
        "estimated_wait_minutes": estimated_wait,
    }


def call_next_patient(db: Session, doctor_id: int, queue_date: date):
    try:
        doctor = db.execute(
            select(Doctor).where(Doctor.id == doctor_id).with_for_update()
        ).scalar_one_or_none()
        if doctor is None or not doctor.is_active:
            raise ValueError("Doctor not found or inactive.")
        token = db.execute(
            select(QueueToken)
            .where(
                QueueToken.doctor_id == doctor_id,
                QueueToken.queue_date == queue_date,
                QueueToken.status == "waiting",
            )
            .order_by(QueueToken.token_number)
            .with_for_update()
        ).scalars().first()
        if token is None:
            raise ValueError("There are no waiting patients in this queue.")
        token.status = "called"
        if token.called_at is None:
            token.called_at = datetime.now()
        db.commit()
        db.refresh(token)
        return token
    except Exception:
        db.rollback()
        raise


def update_queue_status(db: Session, token_id: int, new_status: str):
    try:
        token = db.execute(
            select(QueueToken)
            .where(QueueToken.id == token_id)
            .with_for_update()
        ).scalar_one_or_none()
        if token is None:
            raise ValueError("Queue token not found.")
        if new_status not in ALLOWED_TRANSITIONS.get(token.status, set()):
            raise ValueError(
                f"Cannot change status from {token.status} to {new_status}."
            )

        token.status = new_status
        if new_status == "called" and token.called_at is None:
            token.called_at = datetime.now()
        if new_status == "completed":
            token.completed_at = datetime.now()
            appointment = db.get(Appointment, token.appointment_id)
            if appointment is not None:
                appointment.status = "completed"
        if new_status == "cancelled":
            appointment = db.get(Appointment, token.appointment_id)
            if appointment is not None and appointment.status in {"pending", "confirmed"}:
                appointment.status = "cancelled"

        db.commit()
        db.refresh(token)
        return token
    except Exception:
        db.rollback()
        raise
