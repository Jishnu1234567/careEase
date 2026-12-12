import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.patient import Patient
from app.models.queue_token import QueueToken
from app.models.user import User


logger = logging.getLogger(__name__)


def send_email_notification(recipient: str, subject: str, body: str) -> bool:
    host = os.getenv("SMTP_HOST")
    if not host:
        logger.info("Email notification skipped because SMTP_HOST is not configured.")
        return False

    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM") or username
    use_ssl = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
    if not sender:
        logger.error("Email notification skipped because SMTP_FROM is not configured.")
        return False

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(body)

    try:
        if use_ssl:
            with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=15) as client:
                if username:
                    client.login(username, password or "")
                client.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=15) as client:
                client.ehlo()
                client.starttls(context=ssl.create_default_context())
                client.ehlo()
                if username:
                    client.login(username, password or "")
                client.send_message(message)
        return True
    except (OSError, smtplib.SMTPException):
        # Do not log recipient addresses, message content, or SMTP credentials.
        logger.exception("Email notification delivery failed.")
        return False


def enqueue_appointment_email(
    background_tasks: BackgroundTasks,
    db: Session,
    appointment: Appointment,
    event: str,
):
    patient = db.get(Patient, appointment.patient_id)
    user = db.get(User, patient.user_id) if patient is not None else None
    if user is None or not user.email:
        return
    subject = f"CareEase appointment {event}"
    body = (
        f"Your CareEase appointment has been {event}.\n\n"
        f"Reference: {appointment.id}\n"
        f"Date: {appointment.appointment_date.isoformat()}\n"
        f"Time: {appointment.start_time.strftime('%H:%M')}\n"
        f"Status: {appointment.status}\n\n"
        "For changes or questions, contact the hospital."
    )
    background_tasks.add_task(send_email_notification, user.email, subject, body)


def enqueue_queue_email(
    background_tasks: BackgroundTasks,
    db: Session,
    token: QueueToken,
):
    appointment = db.get(Appointment, token.appointment_id)
    patient = db.get(Patient, appointment.patient_id) if appointment is not None else None
    user = db.get(User, patient.user_id) if patient is not None else None
    if user is None or not user.email:
        return
    body = (
        f"Your CareEase queue token {token.token_number} is now {token.status}.\n"
        f"Queue date: {token.queue_date.isoformat()}\n"
        "Please follow the reception team's instructions."
    )
    background_tasks.add_task(
        send_email_notification,
        user.email,
        "CareEase queue update",
        body,
    )
