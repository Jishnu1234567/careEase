from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Date,
    Time,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
    func
)

from sqlalchemy.orm import relationship

from app.database.base import Base


class Appointment(Base):

    # Database table name
    __tablename__ = "appointments"

    # Primary Key
    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # Foreign Key: Patient
    patient_id = Column(
        Integer,
        ForeignKey("patients.id"),
        nullable=False,
        index=True
    )

    # Foreign Key: Doctor
    doctor_id = Column(
        Integer,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True
    )

    # Appointment Date
    appointment_date = Column(
        Date,
        nullable=False
    )

    # Appointment Time
    start_time = Column(
        Time,
        nullable=False
    )

    end_time = Column(
        Time,
        nullable=False
    )

    # Appointment Status
    status = Column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending"
    )

    # Consultation Information
    reason = Column(
        Text,
        nullable=True
    )

    # Cancellation Information
    cancellation_reason = Column(
        Text,
        nullable=True
    )

    # Relationships
    patient = relationship("Patient")

    doctor = relationship("Doctor")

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

    # Database Constraints
    __table_args__ = (

        CheckConstraint(
            "end_time > start_time",
            name="ck_appointment_valid_time"
        ),

        CheckConstraint(
            "status IN ('pending', 'confirmed', "
            "'cancelled', 'completed', 'no_show')",
            name="ck_appointment_valid_status"
        ),

        Index(
            "ix_doctor_appointment_date",
            "doctor_id",
            "appointment_date"
        ),

        Index(
            "ix_patient_appointment_date",
            "patient_id",
            "appointment_date"
        )
    )

    def __repr__(self):
        return (
            f"<Appointment("
            f"id={self.id}, "
            f"patient_id={self.patient_id}, "
            f"doctor_id={self.doctor_id}, "
            f"status='{self.status}')>"
        )