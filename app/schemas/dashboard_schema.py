from pydantic import BaseModel

from app.schemas.appointment_schema import AppointmentResponse
from app.schemas.queue_schema import QueueTokenResponse


class PatientDashboardResponse(BaseModel):
    upcoming_appointments: list[AppointmentResponse]
    recent_appointments: list[AppointmentResponse]


class DoctorDashboardResponse(BaseModel):
    today_appointments: list[AppointmentResponse]
    upcoming_appointments: list[AppointmentResponse]
    today_queue: list[QueueTokenResponse]


class OperationsDashboardResponse(BaseModel):
    total_patients: int
    active_doctors: int
    active_departments: int
    appointments_today: int
    waiting_queue_today: int
