from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


StaffRole = Literal["admin", "administrator", "receptionist", "doctor"]


class StaffUserCreate(BaseModel):
    full_name: str = Field(..., min_length=3, max_length=100)
    email: EmailStr = Field(..., max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    password: str = Field(..., min_length=12, max_length=128)
    role: StaffRole


class UserStatusUpdate(BaseModel):
    is_active: bool


class StaffUserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    phone: str | None = None
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
