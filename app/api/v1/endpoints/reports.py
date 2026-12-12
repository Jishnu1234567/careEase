from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.report_schema import (
    DepartmentDoctorStatisticsResponse,
    DoctorWorkloadResponse,
    ReportingSummaryResponse,
)
from app.services.report_service import (
    get_department_doctor_statistics,
    get_doctor_workload,
    get_reporting_summary,
)


router = APIRouter(prefix="/reports", tags=["Reporting and Analytics"])


def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role not in {"admin", "administrator"}:
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    return current_user


def _period(start_date: date | None, end_date: date | None):
    end = end_date or date.today()
    start = start_date or (end - timedelta(days=29))
    return start, end


@router.get("/summary", response_model=ReportingSummaryResponse)
def reporting_summary(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    start, end = _period(start_date, end_date)
    try:
        return get_reporting_summary(db, start, end)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get(
    "/departments",
    response_model=list[DepartmentDoctorStatisticsResponse],
)
def department_statistics(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return get_department_doctor_statistics(db)


@router.get("/doctor-workload", response_model=list[DoctorWorkloadResponse])
def doctor_workload(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    start, end = _period(start_date, end_date)
    try:
        return get_doctor_workload(db, start, end)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
