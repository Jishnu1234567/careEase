from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Index,
    func
)

from sqlalchemy.orm import relationship

from app.database.base import Base


class QueueToken(Base):

    # Database table name
    __tablename__ = "queue_tokens"

    # Primary Key
    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # Foreign Key: Appointment
    appointment_id = Column(
        Integer,
        ForeignKey("appointments.id"),
        unique=True,
        nullable=False
    )

    # Foreign Key: Doctor
    doctor_id = Column(
        Integer,
        ForeignKey("doctors.id"),
        nullable=False
    )

    # Queue Information
    queue_date = Column(
        Date,
        nullable=False
    )

    token_number = Column(
        Integer,
        nullable=False
    )

    # Queue Status
    status = Column(
        String(30),
        nullable=False,
        default="waiting",
        server_default="waiting"
    )

    # Queue Timestamps
    issued_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    called_at = Column(
        DateTime,
        nullable=True
    )

    completed_at = Column(
        DateTime,
        nullable=True
    )

    # Relationships
    appointment = relationship("Appointment")

    doctor = relationship("Doctor")

    # Record Timestamps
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

        UniqueConstraint(
            "doctor_id",
            "queue_date",
            "token_number",
            name="uq_doctor_daily_token"
        ),

        CheckConstraint(
            "token_number > 0",
            name="ck_token_positive_number"
        ),

        CheckConstraint(
            "status IN ('waiting', 'called', "
            "'in_consultation', 'completed', "
            "'skipped', 'cancelled')",
            name="ck_valid_queue_status"
        ),

        Index(
            "ix_doctor_queue_date_status",
            "doctor_id",
            "queue_date",
            "status"
        )
    )

    def __repr__(self):
        return (
            f"<QueueToken("
            f"id={self.id}, "
            f"token_number={self.token_number}, "
            f"status='{self.status}')>"
        )