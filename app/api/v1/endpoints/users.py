from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.user_schema import (
    StaffUserCreate,
    StaffUserResponse,
    UserStatusUpdate,
)
from app.services.user_service import create_staff_user, list_staff_users, update_user_status


router = APIRouter(prefix="/users", tags=["Staff User Management"])


def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role not in {"admin", "administrator"}:
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    return current_user


@router.get("/staff", response_model=list[StaffUserResponse])
def list_staff(
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return list_staff_users(db, limit, offset)


@router.post(
    "/staff",
    response_model=StaffUserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_staff(
    request: StaffUserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return create_staff_user(db, request.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.patch("/{user_id}/status", response_model=StaffUserResponse)
def change_user_status(
    user_id: int,
    request: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if user_id == current_user.id and not request.is_active:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
    try:
        return update_user_status(db, user_id, request.is_active)
    except ValueError as error:
        code = 404 if str(error) == "User not found." else 400
        raise HTTPException(status_code=code, detail=str(error)) from error
