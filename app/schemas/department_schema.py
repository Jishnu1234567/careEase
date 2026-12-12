from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


# ==========================================
# DEPARTMENT CREATE REQUEST
# ==========================================

class DepartmentCreate(BaseModel):

    name: str = Field(
        ...,
        min_length=2,
        max_length=100
    )

    description: Optional[str] = None


# ==========================================
# DEPARTMENT UPDATE REQUEST
# ==========================================

class DepartmentUpdate(BaseModel):

    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    description: Optional[str] = None


# ==========================================
# DEPARTMENT STATUS UPDATE
# ==========================================

class DepartmentStatusUpdate(BaseModel):

    is_active: bool


# ==========================================
# DEPARTMENT RESPONSE
# ==========================================

class DepartmentResponse(BaseModel):

    id: int

    name: str

    description: Optional[str] = None

    is_active: bool

    model_config = ConfigDict(
        from_attributes=True
    )