from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    func
)

from app.database.base import Base


class User(Base):

    # Database table name
    __tablename__ = "users"

    # Primary Key
    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # User Information
    full_name = Column(
        String(100),
        nullable=False
    )

    email = Column(
        String(150),
        unique=True,
        index=True,
        nullable=False
    )

    phone = Column(
        String(20),
        nullable=True
    )

    # Authentication
    password_hash = Column(
        String(255),
        nullable=False
    )

    # User Role
    role = Column(
        String(20),
        nullable=False,
        default="patient"
    )

    # Account Status
    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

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
        return f"<User(id={self.id}, email='{self.email}', role='{self.role}')>"