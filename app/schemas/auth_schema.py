from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional


# ==========================================
# PATIENT REGISTRATION REQUEST
# ==========================================

class PatientRegisterRequest(BaseModel):

    full_name: str = Field(..., min_length=3, max_length=150)

    email: EmailStr

    phone: str = Field(..., min_length=10, max_length=15)

    password: str = Field(..., min_length=8, max_length=128)


# ==========================================
# LOGIN REQUEST
# ==========================================

class LoginRequest(BaseModel):

    email: EmailStr

    password: str = Field(..., min_length=1, max_length=128)


# ==========================================
# USER RESPONSE
# ==========================================

class UserResponse(BaseModel):

    id: int

    full_name: str

    email: EmailStr

    phone: Optional[str] = None

    role: str

    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# JWT TOKEN RESPONSE
# ==========================================

class TokenResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"

    user: UserResponse