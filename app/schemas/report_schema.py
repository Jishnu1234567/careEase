from datetime import date

from pydantic import BaseModel


class ReportingSummaryResponse(BaseModel):
    start_date: date
    end_date: date
    total_patients: int
    active_doctors: int
    active_departments: int
    total_appointments: int
    appointment_counts_by_status: dict[str, int]
    completion_rate_percent: float
    average_queue_wait_minutes: float | None


class DepartmentDoctorStatisticsResponse(BaseModel):
    department_id: int
    department_name: str
    total_doctors: int
    active_doctors: int


class DoctorWorkloadResponse(BaseModel):
    doctor_id: int
    doctor_name: str
    appointment_count: int
