from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from decimal import Decimal


# ==========================================
# CREATE DOCTOR
# ==========================================

class DoctorCreate(BaseModel):

    user_id: int = Field(..., gt=0)

    department_id: int = Field(..., gt=0)

    qualification: str = Field(
        ...,
        min_length=2,
        max_length=150
    )

    specialization: Optional[str] = Field(
        default=None,
        max_length=150
    )

    medical_registration_number: Optional[str] = Field(
        default=None,
        max_length=100
    )

    experience_years: int = Field(
        default=0,
        ge=0
    )

    consultation_fee: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2
    )

    bio: Optional[str] = None


# ==========================================
# UPDATE DOCTOR
# ==========================================

class DoctorUpdate(BaseModel):

    department_id: Optional[int] = Field(
        default=None,
        gt=0
    )

    qualification: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=150
    )

    specialization: Optional[str] = Field(
        default=None,
        max_length=150
    )

    medical_registration_number: Optional[str] = Field(
        default=None,
        max_length=100
    )

    experience_years: Optional[int] = Field(
        default=None,
        ge=0
    )

    consultation_fee: Optional[Decimal] = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2
    )

    bio: Optional[str] = None


# ==========================================
# UPDATE DOCTOR STATUS
# ==========================================

class DoctorStatusUpdate(BaseModel):

    is_active: bool


# ==========================================
# USER INFORMATION IN DOCTOR RESPONSE
# ==========================================

class DoctorUserResponse(BaseModel):

    id: int
    full_name: str
    email: str
    phone: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# DEPARTMENT INFORMATION IN DOCTOR RESPONSE
# ==========================================

class DoctorDepartmentResponse(BaseModel):

    id: int
    name: str
    description: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# DOCTOR RESPONSE
# ==========================================

class DoctorResponse(BaseModel):

    id: int
    user_id: int
    department_id: int

    qualification: str
    specialization: Optional[str] = None

    medical_registration_number: Optional[str] = None

    experience_years: int
    consultation_fee: Decimal

    bio: Optional[str] = None

    is_active: bool

    user: DoctorUserResponse
    department: DoctorDepartmentResponse

    model_config = ConfigDict(from_attributes=True)