from pydantic import BaseModel, EmailStr, Field, ConfigDict, model_validator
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


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=12, max_length=128)
    confirm_new_password: str = Field(..., min_length=12, max_length=128)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_new_password:
            raise ValueError("New password confirmation does not match.")
        return self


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
