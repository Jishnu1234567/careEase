from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PatientProfileUpdate(BaseModel):
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    blood_group: str | None = Field(default=None, max_length=5)
    address: str | None = Field(default=None, max_length=2000)
    emergency_contact_name: str | None = Field(default=None, max_length=100)
    emergency_contact_phone: str | None = Field(default=None, max_length=20)

    @model_validator(mode="after")
    def validate_date_of_birth(self):
        if self.date_of_birth is not None and self.date_of_birth > date.today():
            raise ValueError("date_of_birth cannot be in the future.")
        if not self.model_fields_set:
            raise ValueError("At least one profile field must be provided.")
        return self


class PatientUserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PatientResponse(BaseModel):
    id: int
    user_id: int
    date_of_birth: date | None = None
    gender: str | None = None
    blood_group: str | None = None
    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    created_at: datetime
    updated_at: datetime
    user: PatientUserResponse

    model_config = ConfigDict(from_attributes=True)
