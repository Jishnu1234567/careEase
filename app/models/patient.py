from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Date,
    DateTime,
    ForeignKey,
    func
)

from sqlalchemy.orm import relationship

from app.database.base import Base


class Patient(Base):

    # Database table name
    __tablename__ = "patients"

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

    # Personal Information
    date_of_birth = Column(
        Date,
        nullable=True
    )

    gender = Column(
        String(20),
        nullable=True
    )

    blood_group = Column(
        String(5),
        nullable=True
    )

    address = Column(
        Text,
        nullable=True
    )

    # Emergency Contact Information
    emergency_contact_name = Column(
        String(100),
        nullable=True
    )

    emergency_contact_phone = Column(
        String(20),
        nullable=True
    )

    # Relationship with User
    user = relationship("User")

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
            f"<Patient(id={self.id}, "
            f"user_id={self.user_id})>"
        )