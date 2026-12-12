from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.api.v1.endpoints.auth import get_current_user, get_optional_current_user
from app.models.user import User

from app.schemas.doctor_schema import (
    DoctorCreate,
    DoctorUpdate,
    DoctorStatusUpdate,
    DoctorResponse
)

from app.services.doctor_service import (
    create_doctor,
    get_all_doctors,
    get_doctors_by_department,
    search_doctors,
    get_doctor_by_id,
    update_doctor,
    update_doctor_status
)


router = APIRouter(
    prefix="/doctors",
    tags=["Doctor Management"]
)


def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role not in {"admin", "administrator"}:
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    return current_user


# ==========================================
# CREATE DOCTOR
# ==========================================

@router.post(
    "/",
    response_model=DoctorResponse,
    status_code=status.HTTP_201_CREATED
)
def register_doctor(
    doctor_data: DoctorCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return create_doctor(
            db,
            doctor_data.model_dump()
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# ==========================================
# GET ALL ACTIVE DOCTORS
# ==========================================

@router.get(
    "/",
    response_model=list[DoctorResponse]
)
def list_doctors(
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    # Public discovery always returns active doctors. Only administrators may
    # request inactive profiles so they can reactivate them in the dashboard.
    if not active_only:
        if current_user is None or current_user.role not in {"admin", "administrator"}:
            raise HTTPException(status_code=403, detail="Administrator access is required.")
    return get_all_doctors(db, active_only=active_only)


# ==========================================
# SEARCH DOCTORS
# ==========================================

@router.get(
    "/search",
    response_model=list[DoctorResponse]
)
def search_doctor_list(
    search_term: str,
    db: Session = Depends(get_db)
):
    if not search_term.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search term cannot be empty."
        )

    return search_doctors(db, search_term)


# ==========================================
# GET DOCTORS BY DEPARTMENT
# ==========================================

@router.get(
    "/department/{department_id}",
    response_model=list[DoctorResponse]
)
def list_doctors_by_department(
    department_id: int,
    db: Session = Depends(get_db)
):
    return get_doctors_by_department(
        db,
        department_id
    )


# ==========================================
# GET DOCTOR BY ID
# ==========================================

@router.get(
    "/{doctor_id}",
    response_model=DoctorResponse
)
def get_doctor_details(
    doctor_id: int,
    db: Session = Depends(get_db)
):
    doctor = get_doctor_by_id(
        db,
        doctor_id
    )

    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found."
        )

    return doctor


# ==========================================
# UPDATE DOCTOR PROFILE
# ==========================================

@router.put(
    "/{doctor_id}",
    response_model=DoctorResponse
)
def update_doctor_details(
    doctor_id: int,
    doctor_data: DoctorUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return update_doctor(
            db,
            doctor_id,
            doctor_data.model_dump(exclude_unset=True)
        )

    except ValueError as e:
        error_message = str(e)

        if error_message == "Doctor not found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error_message
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message
        )


# ==========================================
# UPDATE DOCTOR STATUS
# ==========================================

@router.patch(
    "/{doctor_id}/status",
    response_model=DoctorResponse
)
def change_doctor_status(
    doctor_id: int,
    status_data: DoctorStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return update_doctor_status(
            db,
            doctor_id,
            status_data.is_active
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
