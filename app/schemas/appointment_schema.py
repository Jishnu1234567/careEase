from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field


class AppointmentCreate(BaseModel):
    doctor_id: int = Field(..., gt=0)
    appointment_date: date
    start_time: time
    reason: str | None = Field(default=None, max_length=2000)
    patient_id: int | None = Field(default=None, gt=0)


class AppointmentReschedule(BaseModel):
    appointment_date: date
    start_time: time


class AppointmentCancel(BaseModel):
    cancellation_reason: str | None = Field(default=None, max_length=1000)


class AvailableSlotResponse(BaseModel):
    start_time: time
    end_time: time


class AvailabilityResponse(BaseModel):
    doctor_id: int
    appointment_date: date
    slots: list[AvailableSlotResponse]


class AppointmentResponse(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    appointment_date: date
    start_time: time
    end_time: time
    status: str
    reason: str | None = None
    cancellation_reason: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
