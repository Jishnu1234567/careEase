from datetime import date

from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.queue_token import QueueToken
from app.models.user import User


def _validate_period(start_date: date, end_date: date):
    if start_date > end_date:
        raise ValueError("start_date must be on or before end_date.")
    if (end_date - start_date).days > 366:
        raise ValueError("Report date range cannot exceed 366 days.")


def get_reporting_summary(db: Session, start_date: date, end_date: date):
    _validate_period(start_date, end_date)
    status_rows = db.execute(
        select(Appointment.status, func.count(Appointment.id))
        .where(Appointment.appointment_date.between(start_date, end_date))
        .group_by(Appointment.status)
    ).all()
    counts = {str(status): int(count) for status, count in status_rows}
    total_appointments = sum(counts.values())
    completed = counts.get("completed", 0)

    wait_rows = db.execute(
        select(QueueToken.issued_at, QueueToken.called_at).where(
            QueueToken.queue_date.between(start_date, end_date),
            QueueToken.called_at.is_not(None),
        )
    ).all()
    wait_minutes = [
        max(0.0, (called_at - issued_at).total_seconds() / 60)
        for issued_at, called_at in wait_rows
        if issued_at is not None and called_at is not None
    ]

    return {
        "start_date": start_date,
        "end_date": end_date,
        "total_patients": db.execute(select(func.count(Patient.id))).scalar_one(),
        "active_doctors": db.execute(
            select(func.count(Doctor.id)).where(Doctor.is_active.is_(True))
        ).scalar_one(),
        "active_departments": db.execute(
            select(func.count(Department.id)).where(Department.is_active.is_(True))
        ).scalar_one(),
        "total_appointments": total_appointments,
        "appointment_counts_by_status": counts,
        "completion_rate_percent": round(completed * 100 / total_appointments, 2)
        if total_appointments
        else 0.0,
        "average_queue_wait_minutes": round(sum(wait_minutes) / len(wait_minutes), 2)
        if wait_minutes
        else None,
    }


def get_department_doctor_statistics(db: Session):
    active_count = func.sum(
        case((Doctor.is_active.is_(True), 1), else_=0)
    )
    rows = db.execute(
        select(
            Department.id,
            Department.name,
            func.count(Doctor.id),
            active_count,
        )
        .outerjoin(Doctor, Doctor.department_id == Department.id)
        .group_by(Department.id, Department.name)
        .order_by(Department.name)
    ).all()
    return [
        {
            "department_id": department_id,
            "department_name": name,
            "total_doctors": int(total or 0),
            "active_doctors": int(active or 0),
        }
        for department_id, name, total, active in rows
    ]


def get_doctor_workload(db: Session, start_date: date, end_date: date):
    _validate_period(start_date, end_date)
    rows = db.execute(
        select(
            Doctor.id,
            User.full_name,
            func.count(Appointment.id),
        )
        .join(User, User.id == Doctor.user_id)
        .outerjoin(
            Appointment,
            and_(
                Appointment.doctor_id == Doctor.id,
                Appointment.appointment_date.between(start_date, end_date),
            ),
        )
        .group_by(Doctor.id, User.full_name)
        .order_by(func.count(Appointment.id).desc(), Doctor.id)
    ).all()
    return [
        {"doctor_id": doctor_id, "doctor_name": name, "appointment_count": count}
        for doctor_id, name, count in rows
    ]
