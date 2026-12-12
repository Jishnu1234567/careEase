from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    Numeric,
    func
)

from sqlalchemy.orm import relationship

from app.database.base import Base


class Doctor(Base):

    # Database table name
    __tablename__ = "doctors"

    # Primary Key
    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # Foreign Key: User Account
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    # Foreign Key: Department
    department_id = Column(
        Integer,
        ForeignKey("departments.id"),
        nullable=False
    )

    # Professional Information
    qualification = Column(
        String(150),
        nullable=False
    )

    specialization = Column(
        String(150),
        nullable=True
    )

    medical_registration_number = Column(
        String(100),
        unique=True,
        nullable=True
    )

    experience_years = Column(
        Integer,
        default=0,
        nullable=False
    )

    consultation_fee = Column(
        Numeric(10, 2),
        nullable=False,
        default=0.00
    )

    bio = Column(
        Text,
        nullable=True
    )

    # Doctor Status
    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    # Relationships
    user = relationship("User")

    department = relationship("Department")

    # Timestamps
    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    def __repr__(self):
        return (
            f"<Doctor(id={self.id}, "
            f"user_id={self.user_id}, "
            f"department_id={self.department_id})>"
        )