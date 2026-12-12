from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user
from app.database.connection import get_db
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.user import User
from app.schemas.patient_schema import PatientProfileUpdate, PatientResponse
from app.services.patient_service import (
    get_patient_by_id,
    get_patient_by_user_id,
    search_patients,
    update_patient_fields,
)


router = APIRouter(prefix="/patients", tags=["Patient Management"])
OPERATIONAL_ROLES = {"admin", "administrator", "receptionist"}


def _doctor_has_care_relationship(db: Session, user_id: int, patient_id: int) -> bool:
    statement = (
        select(Appointment.id)
        .join(Doctor, Doctor.id == Appointment.doctor_id)
        .where(Doctor.user_id == user_id, Appointment.patient_id == patient_id)
        .limit(1)
    )
    return db.execute(statement).first() is not None


@router.get("/me", response_model=PatientResponse)
def my_patient_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "patient":
        raise HTTPException(status_code=403, detail="Patient access is required.")
    patient = get_patient_by_user_id(db, current_user.id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient profile not found.")
    return patient


@router.put("/me", response_model=PatientResponse)
def update_my_patient_profile(
    request: PatientProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "patient":
        raise HTTPException(status_code=403, detail="Patient access is required.")
    patient = get_patient_by_user_id(db, current_user.id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient profile not found.")
    updated = update_patient_fields(
        db, patient.id, request.model_dump(exclude_unset=True),
    )
    return get_patient_by_id(db, updated.id)


@router.get("", response_model=list[PatientResponse])
def list_patients(
    search_term: str | None = Query(default=None, max_length=150),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in OPERATIONAL_ROLES:
        raise HTTPException(status_code=403, detail="Staff access is required.")
    return search_patients(db, search_term, limit, offset)


@router.get("/{patient_id}", response_model=PatientResponse)
def patient_details(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    patient = get_patient_by_id(db, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found.")
    allowed = current_user.role in OPERATIONAL_ROLES or (
        current_user.role == "doctor"
        and _doctor_has_care_relationship(db, current_user.id, patient_id)
    )
    if not allowed:
        raise HTTPException(status_code=403, detail="You cannot access this patient profile.")
    return patient
