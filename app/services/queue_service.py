from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.queue_token import QueueToken
from app.models.appointment import Appointment


# Allowed queue status transitions
ALLOWED_TRANSITIONS = {
    "waiting": ["called", "skipped", "cancelled"],
    "called": ["in_consultation", "skipped", "cancelled"],
    "in_consultation": ["completed"],
    "skipped": ["called", "cancelled"],
    "completed": [],
    "cancelled": []
}


def get_queue_token(db: Session, token_id: int):

    return db.execute(
        select(QueueToken).where(
            QueueToken.id == token_id
        )
    ).scalar_one_or_none()


def update_queue_status(
    db: Session,
    token_id: int,
    new_status: str
):

    token = get_queue_token(db, token_id)

    if not token:
        raise ValueError("Queue token not found.")

    current_status = token.status

    # Validate status transition
    allowed_statuses = ALLOWED_TRANSITIONS.get(
        current_status, []
    )

    if new_status not in allowed_statuses:
        raise ValueError(
            f"Cannot change status from "
            f"{current_status} to {new_status}."
        )

    # Update token status
    token.status = new_status

    # Record when patient is called
    if new_status == "called" and token.called_at is None:
        token.called_at = datetime.now()

    # Record consultation completion
    if new_status == "completed":
        token.completed_at = datetime.now()

        appointment = db.get(
            Appointment,
            token.appointment_id
        )

        if appointment:
            appointment.status = "completed"

    try:

        db.commit()
        db.refresh(token)

        return token

    except Exception:

        db.rollback()
        raise


def get_doctor_daily_queue(
    db: Session,
    doctor_id: int,
    queue_date
):

    return db.execute(
        select(QueueToken)
        .where(
            QueueToken.doctor_id == doctor_id,
            QueueToken.queue_date == queue_date
        )
        .order_by(QueueToken.token_number)
    ).scalars().all()