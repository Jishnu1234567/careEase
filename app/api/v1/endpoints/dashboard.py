from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user
from app.database.connection import get_db
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.user import User
from app.schemas.dashboard_schema import (
    DoctorDashboardResponse,
    OperationsDashboardResponse,
    PatientDashboardResponse,
)
from app.services.dashboard_service import (
    get_doctor_dashboard,
    get_operations_dashboard,
    get_patient_dashboard,
)


router = APIRouter(prefix="/dashboard", tags=["Role Dashboards"])
OPERATIONS_ROLES = {"admin", "administrator", "receptionist"}


@router.get("/patient", response_model=PatientDashboardResponse)
def patient_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "patient":
        raise HTTPException(status_code=403, detail="Patient access is required.")
    patient = db.execute(
        select(Patient).where(Patient.user_id == current_user.id)
    ).scalar_one_or_none()
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient profile not found.")
    return get_patient_dashboard(db, patient.id)


@router.get("/doctor", response_model=DoctorDashboardResponse)
def doctor_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "doctor":
        raise HTTPException(status_code=403, detail="Doctor access is required.")
    doctor = db.execute(
        select(Doctor).where(Doctor.user_id == current_user.id)
    ).scalar_one_or_none()
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor profile not found.")
    return get_doctor_dashboard(db, doctor.id)


@router.get("/operations", response_model=OperationsDashboardResponse)
def operations_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in OPERATIONS_ROLES:
        raise HTTPException(status_code=403, detail="Staff access is required.")
    return get_operations_dashboard(db)
