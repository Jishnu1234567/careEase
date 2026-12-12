from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.schemas.department_schema import (
    DepartmentCreate,
    DepartmentUpdate,
    DepartmentStatusUpdate,
    DepartmentResponse
)

from app.services.department_service import (
    create_department,
    get_departments,
    get_department_by_id,
    update_department,
    update_department_status
)


# ==========================================
# DEPARTMENT ROUTER
# ==========================================

router = APIRouter(
    prefix="/departments",
    tags=["Department Management"]
)


# ==========================================
# CREATE DEPARTMENT
# ==========================================

@router.post(
    "/",
    response_model=DepartmentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_new_department(
    request: DepartmentCreate,
    db: Session = Depends(get_db)
):

    try:

        department = create_department(
            db=db,
            name=request.name,
            description=request.description
        )

        return department

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ==========================================
# GET ALL DEPARTMENTS
# ==========================================

@router.get(
    "/",
    response_model=list[DepartmentResponse]
)
def list_departments(
    active_only: bool = False,
    db: Session = Depends(get_db)
):

    return get_departments(
        db=db,
        active_only=active_only
    )


# ==========================================
# GET DEPARTMENT BY ID
# ==========================================

@router.get(
    "/{department_id}",
    response_model=DepartmentResponse
)
def retrieve_department(
    department_id: int,
    db: Session = Depends(get_db)
):

    department = get_department_by_id(
        db=db,
        department_id=department_id
    )

    if not department:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found."
        )

    return department


# ==========================================
# UPDATE DEPARTMENT
# ==========================================

@router.put(
    "/{department_id}",
    response_model=DepartmentResponse
)
def edit_department(
    department_id: int,
    request: DepartmentUpdate,
    db: Session = Depends(get_db)
):

    try:

        update_data = request.model_dump(
            exclude_unset=True
        )

        department = update_department(
            db=db,
            department_id=department_id,
            update_data=update_data
        )

        return department

    except ValueError as error:

        message = str(error)

        error_status = (
            status.HTTP_404_NOT_FOUND
            if message == "Department not found."
            else status.HTTP_409_CONFLICT
        )

        raise HTTPException(
            status_code=error_status,
            detail=message
        )


# ==========================================
# UPDATE DEPARTMENT STATUS
# ==========================================

@router.patch(
    "/{department_id}/status",
    response_model=DepartmentResponse
)
def change_department_status(
    department_id: int,
    request: DepartmentStatusUpdate,
    db: Session = Depends(get_db)
):

    try:

        department = update_department_status(
            db=db,
            department_id=department_id,
            is_active=request.is_active
        )

        return department

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )