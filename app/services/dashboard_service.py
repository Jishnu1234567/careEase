from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.queue_token import QueueToken


ACTIVE_APPOINTMENTS = ("pending", "confirmed")
ACTIVE_QUEUE = ("waiting", "called", "in_consultation")


def get_patient_dashboard(db: Session, patient_id: int):
    upcoming = db.execute(
        select(Appointment)
        .where(
            Appointment.patient_id == patient_id,
            Appointment.appointment_date >= date.today(),
            Appointment.status.in_(ACTIVE_APPOINTMENTS),
        )
        .order_by(Appointment.appointment_date, Appointment.start_time)
        .limit(10)
    ).scalars().all()
    recent = db.execute(
        select(Appointment)
        .where(Appointment.patient_id == patient_id)
        .order_by(Appointment.appointment_date.desc(), Appointment.start_time.desc())
        .limit(5)
    ).scalars().all()
    return {"upcoming_appointments": upcoming, "recent_appointments": recent}


def get_doctor_dashboard(db: Session, doctor_id: int):
    today_appointments = db.execute(
        select(Appointment)
        .where(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == date.today(),
            Appointment.status != "cancelled",
        )
        .order_by(Appointment.start_time)
    ).scalars().all()
    upcoming = db.execute(
        select(Appointment)
        .where(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date > date.today(),
            Appointment.status.in_(ACTIVE_APPOINTMENTS),
        )
        .order_by(Appointment.appointment_date, Appointment.start_time)
        .limit(10)
    ).scalars().all()
    queue = db.execute(
        select(QueueToken)
        .where(
            QueueToken.doctor_id == doctor_id,
            QueueToken.queue_date == date.today(),
            QueueToken.status.in_(ACTIVE_QUEUE),
        )
        .order_by(QueueToken.token_number)
    ).scalars().all()
    return {
        "today_appointments": today_appointments,
        "upcoming_appointments": upcoming,
        "today_queue": queue,
    }


def get_operations_dashboard(db: Session):
    def count(statement):
        return db.execute(statement).scalar_one()

    return {
        "total_patients": count(select(func.count(Patient.id))),
        "active_doctors": count(
            select(func.count(Doctor.id)).where(Doctor.is_active.is_(True))
        ),
        "active_departments": count(
            select(func.count(Department.id)).where(Department.is_active.is_(True))
        ),
        "appointments_today": count(
            select(func.count(Appointment.id)).where(
                Appointment.appointment_date == date.today()
            )
        ),
        "waiting_queue_today": count(
            select(func.count(QueueToken.id)).where(
                QueueToken.queue_date == date.today(),
                QueueToken.status == "waiting",
            )
        ),
    }
