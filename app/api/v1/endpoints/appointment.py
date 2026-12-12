from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user
from app.database.connection import get_db
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.user import User
from app.schemas.appointment_schema import (
    AppointmentCancel,
    AppointmentCreate,
    AppointmentResponse,
    AppointmentReschedule,
    AvailabilityResponse,
)
from app.services.appointment_service import (
    cancel_appointment,
    create_appointment,
    get_all_appointments,
    get_appointment_by_id,
    get_available_slots,
    get_doctor_appointments,
    get_patient_appointments,
    reschedule_appointment,
)
from app.services.notification_service import enqueue_appointment_email


router = APIRouter(prefix="/appointments", tags=["Appointment Management"])
availability_router = APIRouter(tags=["Appointment Availability"])
OPERATIONAL_ROLES = {"admin", "administrator", "receptionist"}


def _raise_service_error(error: ValueError):
    message = str(error)
    not_found = {
        "Appointment not found.",
        "Patient not found.",
        "Doctor not found or inactive.",
    }
    code = status.HTTP_404_NOT_FOUND if message in not_found else status.HTTP_400_BAD_REQUEST
    raise HTTPException(status_code=code, detail=message)


def _patient_for_user(db: Session, user_id: int):
    return db.execute(
        select(Patient).where(Patient.user_id == user_id)
    ).scalar_one_or_none()


def _doctor_for_user(db: Session, user_id: int):
    return db.execute(
        select(Doctor).where(Doctor.user_id == user_id)
    ).scalar_one_or_none()


def _can_view_appointment(db: Session, user: User, appointment: Appointment) -> bool:
    if user.role in OPERATIONAL_ROLES:
        return True
    if user.role == "patient":
        patient = db.get(Patient, appointment.patient_id)
        return patient is not None and patient.user_id == user.id
    if user.role == "doctor":
        doctor = db.get(Doctor, appointment.doctor_id)
        return doctor is not None and doctor.user_id == user.id
    return False


def _can_manage_appointment(db: Session, user: User, appointment: Appointment) -> bool:
    if user.role in OPERATIONAL_ROLES:
        return True
    if user.role == "patient":
        patient = db.get(Patient, appointment.patient_id)
        return patient is not None and patient.user_id == user.id
    return False


@availability_router.get(
    "/doctors/{doctor_id}/availability",
    response_model=AvailabilityResponse,
)
def doctor_availability(
    doctor_id: int,
    appointment_date: date = Query(...),
    db: Session = Depends(get_db),
):
    try:
        return {
            "doctor_id": doctor_id,
            "appointment_date": appointment_date,
            "slots": get_available_slots(db, doctor_id, appointment_date),
        }
    except ValueError as error:
        _raise_service_error(error)


@router.post(
    "",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def book_appointment(
    appointment_data: AppointmentCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "patient":
        patient = _patient_for_user(db, current_user.id)
        if patient is None:
            raise HTTPException(status_code=404, detail="Patient profile not found.")
        patient_id = patient.id
    elif current_user.role in OPERATIONAL_ROLES:
        if appointment_data.patient_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="patient_id is required for staff bookings.",
            )
        patient_id = appointment_data.patient_id
    else:
        raise HTTPException(status_code=403, detail="You cannot book appointments.")

    try:
        appointment = create_appointment(
            db=db,
            patient_id=patient_id,
            doctor_id=appointment_data.doctor_id,
            appointment_date=appointment_data.appointment_date,
            start_time=appointment_data.start_time,
            reason=appointment_data.reason,
        )
        enqueue_appointment_email(background_tasks, db, appointment, "booked")
        return appointment
    except ValueError as error:
        _raise_service_error(error)


@router.get("/me", response_model=list[AppointmentResponse])
def my_appointments(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "patient":
        patient = _patient_for_user(db, current_user.id)
        if patient is None:
            raise HTTPException(status_code=404, detail="Patient profile not found.")
        return get_patient_appointments(db, patient.id, limit, offset)
    if current_user.role == "doctor":
        doctor = _doctor_for_user(db, current_user.id)
        if doctor is None:
            raise HTTPException(status_code=404, detail="Doctor profile not found.")
        return get_doctor_appointments(db, doctor.id, limit, offset)
    if current_user.role in OPERATIONAL_ROLES:
        return get_all_appointments(db, limit, offset)
    raise HTTPException(status_code=403, detail="You cannot view appointments.")


@router.get("", response_model=list[AppointmentResponse])
def list_appointments(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in OPERATIONAL_ROLES:
        raise HTTPException(status_code=403, detail="Staff access is required.")
    return get_all_appointments(db, limit, offset)


@router.get("/{appointment_id}", response_model=AppointmentResponse)
def appointment_details(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    appointment = get_appointment_by_id(db, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if not _can_view_appointment(db, current_user, appointment):
        raise HTTPException(status_code=403, detail="You cannot view this appointment.")
    return appointment


@router.put("/{appointment_id}/reschedule", response_model=AppointmentResponse)
def reschedule(
    appointment_id: int,
    request: AppointmentReschedule,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    appointment = get_appointment_by_id(db, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if not _can_manage_appointment(db, current_user, appointment):
        raise HTTPException(status_code=403, detail="You cannot reschedule this appointment.")
    try:
        appointment = reschedule_appointment(
            db, appointment_id, request.appointment_date, request.start_time,
        )
        enqueue_appointment_email(background_tasks, db, appointment, "rescheduled")
        return appointment
    except ValueError as error:
        _raise_service_error(error)


@router.patch("/{appointment_id}/cancel", response_model=AppointmentResponse)
def cancel(
    appointment_id: int,
    request: AppointmentCancel,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    appointment = get_appointment_by_id(db, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if not _can_manage_appointment(db, current_user, appointment):
        raise HTTPException(status_code=403, detail="You cannot cancel this appointment.")
    try:
        appointment = cancel_appointment(db, appointment_id, request.cancellation_reason)
        enqueue_appointment_email(background_tasks, db, appointment, "cancelled")
        return appointment
    except ValueError as error:
        _raise_service_error(error)
