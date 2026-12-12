from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user
from app.database.connection import get_db
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.queue_token import QueueToken
from app.models.user import User
from app.schemas.queue_schema import (
    QueuePositionResponse,
    QueueStatusUpdate,
    QueueTokenResponse,
)
from app.services.queue_service import (
    call_next_patient,
    get_doctor_daily_queue,
    get_patient_daily_tokens,
    get_queue_position,
    get_queue_token,
    issue_queue_token,
    update_queue_status,
)
from app.services.notification_service import enqueue_queue_email


router = APIRouter(prefix="/queue", tags=["Queue and Token Management"])
OPERATIONAL_ROLES = {"admin", "administrator", "receptionist"}


def _raise_queue_error(error: ValueError):
    message = str(error)
    if message in {"Appointment not found.", "Queue token not found.", "Doctor not found or inactive."}:
        code = status.HTTP_404_NOT_FOUND
    elif message == "There are no waiting patients in this queue.":
        code = status.HTTP_409_CONFLICT
    else:
        code = status.HTTP_400_BAD_REQUEST
    raise HTTPException(status_code=code, detail=message)


def _can_view_token(db: Session, user: User, token: QueueToken) -> bool:
    if user.role in OPERATIONAL_ROLES:
        return True
    if user.role == "doctor":
        doctor = db.get(Doctor, token.doctor_id)
        return doctor is not None and doctor.user_id == user.id
    if user.role == "patient":
        patient = db.query(Patient).filter(Patient.user_id == user.id).first()
        appointment = db.get(Appointment, token.appointment_id)
        return patient is not None and appointment is not None and appointment.patient_id == patient.id
    return False


def _can_operate_doctor_queue(db: Session, user: User, doctor_id: int) -> bool:
    if user.role in OPERATIONAL_ROLES:
        return True
    if user.role == "doctor":
        doctor = db.get(Doctor, doctor_id)
        return doctor is not None and doctor.user_id == user.id
    return False


@router.post(
    "/appointments/{appointment_id}/token",
    response_model=QueueTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_token(
    appointment_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in OPERATIONAL_ROLES:
        raise HTTPException(status_code=403, detail="Receptionist or administrator access is required.")
    try:
        token = issue_queue_token(db, appointment_id)
        enqueue_queue_email(background_tasks, db, token)
        return token
    except ValueError as error:
        _raise_queue_error(error)


@router.get("/me", response_model=list[QueueTokenResponse])
def my_daily_tokens(
    queue_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "patient":
        raise HTTPException(status_code=403, detail="Patient access is required.")
    patient = db.query(Patient).filter(Patient.user_id == current_user.id).first()
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient profile not found.")
    return get_patient_daily_tokens(db, patient.id, queue_date or date.today())


@router.get("/tokens/{token_id}/position", response_model=QueuePositionResponse)
def token_position(
    token_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    token = get_queue_token(db, token_id)
    if token is None:
        raise HTTPException(status_code=404, detail="Queue token not found.")
    if not _can_view_token(db, current_user, token):
        raise HTTPException(status_code=403, detail="You cannot view this queue token.")
    try:
        return get_queue_position(db, token_id)
    except ValueError as error:
        _raise_queue_error(error)


@router.get("/doctors/{doctor_id}/today", response_model=list[QueueTokenResponse])
def doctor_daily_queue(
    doctor_id: int,
    limit: int = Query(200, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not _can_operate_doctor_queue(db, current_user, doctor_id):
        raise HTTPException(status_code=403, detail="You cannot view this doctor's queue.")
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found.")
    return get_doctor_daily_queue(db, doctor_id, date.today(), limit)


@router.post(
    "/doctors/{doctor_id}/call-next",
    response_model=QueueTokenResponse,
)
def call_next(
    doctor_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not _can_operate_doctor_queue(db, current_user, doctor_id):
        raise HTTPException(status_code=403, detail="You cannot operate this doctor's queue.")
    try:
        token = call_next_patient(db, doctor_id, date.today())
        enqueue_queue_email(background_tasks, db, token)
        return token
    except ValueError as error:
        _raise_queue_error(error)


@router.patch("/tokens/{token_id}/status", response_model=QueueTokenResponse)
def change_token_status(
    token_id: int,
    update: QueueStatusUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    token = get_queue_token(db, token_id)
    if token is None:
        raise HTTPException(status_code=404, detail="Queue token not found.")
    if not _can_operate_doctor_queue(db, current_user, token.doctor_id):
        raise HTTPException(status_code=403, detail="You cannot update this queue token.")
    try:
        token = update_queue_status(db, token_id, update.status)
        enqueue_queue_email(background_tasks, db, token)
        return token
    except ValueError as error:
        _raise_queue_error(error)
