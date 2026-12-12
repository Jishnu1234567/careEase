from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class QueueStatusUpdate(BaseModel):
    status: Literal["called", "in_consultation", "completed", "skipped", "cancelled"]


class QueueTokenResponse(BaseModel):
    id: int
    appointment_id: int
    doctor_id: int
    queue_date: date
    token_number: int
    status: str
    issued_at: datetime
    called_at: datetime | None = None
    completed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class QueuePositionResponse(BaseModel):
    token_id: int
    doctor_id: int
    queue_date: date
    token_number: int
    status: str
    position: int | None
    people_ahead: int
    estimated_wait_minutes: int
