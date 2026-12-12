from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.api.v1.endpoints.auth import get_current_user
from app.models.user import User
from app.schemas.doctor_schedule_schema import (
    DoctorScheduleCreate,
    DoctorScheduleResponse,
    DoctorScheduleStatusUpdate,
    DoctorScheduleUpdate,
)
from app.services.doctor_schedule_service import (
    create_doctor_schedule,
    get_doctor_schedule_by_id,
    get_doctor_schedules,
    update_doctor_schedule,
    update_doctor_schedule_status,
)


router = APIRouter(tags=["Doctor Schedule Management"])


def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role not in {"admin", "administrator"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is required.",
        )


def _raise_schedule_error(error: ValueError):
    message = str(error)
    code = (
        status.HTTP_404_NOT_FOUND
        if message in {"Doctor not found.", "Doctor schedule not found."}
        else status.HTTP_400_BAD_REQUEST
    )
    raise HTTPException(status_code=code, detail=message)


@router.post(
    "/doctors/{doctor_id}/schedules",
    response_model=DoctorScheduleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_schedule(
    doctor_id: int,
    schedule_data: DoctorScheduleCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return create_doctor_schedule(db, doctor_id, schedule_data.model_dump())
    except ValueError as error:
        _raise_schedule_error(error)


@router.get(
    "/doctors/{doctor_id}/schedules",
    response_model=list[DoctorScheduleResponse],
)
def list_schedules(
    doctor_id: int,
    db: Session = Depends(get_db),
):
    try:
        return get_doctor_schedules(db, doctor_id)
    except ValueError as error:
        _raise_schedule_error(error)


@router.get(
    "/doctors/{doctor_id}/schedules/all",
    response_model=list[DoctorScheduleResponse],
)
def list_all_schedules(
    doctor_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return get_doctor_schedules(db, doctor_id, active_only=False)
    except ValueError as error:
        _raise_schedule_error(error)


@router.get(
    "/doctor-schedules/{schedule_id}",
    response_model=DoctorScheduleResponse,
)
def get_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return get_doctor_schedule_by_id(db, schedule_id)
    except ValueError as error:
        _raise_schedule_error(error)


@router.put(
    "/doctor-schedules/{schedule_id}",
    response_model=DoctorScheduleResponse,
)
def edit_schedule(
    schedule_id: int,
    schedule_data: DoctorScheduleUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return update_doctor_schedule(
            db, schedule_id, schedule_data.model_dump(exclude_unset=True),
        )
    except ValueError as error:
        _raise_schedule_error(error)


@router.patch(
    "/doctor-schedules/{schedule_id}/status",
    response_model=DoctorScheduleResponse,
)
def change_schedule_status(
    schedule_id: int,
    status_data: DoctorScheduleStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return update_doctor_schedule_status(
            db, schedule_id, status_data.is_active,
        )
    except ValueError as error:
        _raise_schedule_error(error)
