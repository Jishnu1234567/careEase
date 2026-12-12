from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    DateTime,
    func
)

from app.database.base import Base


class Department(Base):

    # Database table name
    __tablename__ = "departments"

    # Primary Key
    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # Department Information
    name = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    description = Column(
        Text,
        nullable=True
    )

    # Department Status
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
        return f"<Department(id={self.id}, name='{self.name}')>"