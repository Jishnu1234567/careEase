from sqlalchemy import (
    Column,
    Integer,
    Boolean,
    DateTime,
    Time,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func
)

from sqlalchemy.orm import relationship

from app.database.base import Base


class DoctorSchedule(Base):

    # Database table name
    __tablename__ = "doctor_schedules"

    # Primary Key
    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # Foreign Key: Doctor
    doctor_id = Column(
        Integer,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True
    )

    # Day of the week
    # 0 = Monday, 6 = Sunday
    day_of_week = Column(
        Integer,
        nullable=False
    )

    # Consultation timings
    start_time = Column(
        Time,
        nullable=False
    )

    end_time = Column(
        Time,
        nullable=False
    )

    # Appointment duration in minutes
    slot_duration_minutes = Column(
        Integer,
        nullable=False,
        default=20
    )

    # Schedule status
    is_active = Column(
        Boolean,
        nullable=False,
        default=True
    )

    # Relationship with Doctor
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

    # Database constraints
    __table_args__ = (

        UniqueConstraint(
            "doctor_id",
            "day_of_week",
            "start_time",
            name="uq_doctor_schedule_day_start"
        ),

        CheckConstraint(
            "day_of_week >= 0 AND day_of_week <= 6",
            name="ck_schedule_valid_day"
        ),

        CheckConstraint(
            "end_time > start_time",
            name="ck_schedule_valid_time"
        ),

        CheckConstraint(
            "slot_duration_minutes > 0",
            name="ck_schedule_valid_duration"
        )
    )

    def __repr__(self):
        return (
            f"<DoctorSchedule("
            f"id={self.id}, "
            f"doctor_id={self.doctor_id}, "
            f"day={self.day_of_week})>"
        )