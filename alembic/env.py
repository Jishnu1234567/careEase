import os
import sys
import app.models

from logging.config import fileConfig

from alembic import context

from sqlalchemy import pool

# --------------------------------------------------
# 1. Add project root to Python path
# --------------------------------------------------

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

sys.path.insert(0, PROJECT_ROOT)


# --------------------------------------------------
# 2. Import database configuration
# --------------------------------------------------

from app.database.base import Base
from app.database.connection import engine, database_url

# Import models for Alembic autogeneration
from app.models.user import User
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.doctor_schedule import DoctorSchedule
from app.models.appointment import Appointment
from app.models.queue_token import QueueToken
from app.models.knowledge_chunk import KnowledgeChunk


# --------------------------------------------------
# 3. Alembic configuration
# --------------------------------------------------

config = context.config


# --------------------------------------------------
# 4. Configure Python logging
# --------------------------------------------------

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# --------------------------------------------------
# 5. Model metadata for autogenerate
# --------------------------------------------------

target_metadata = Base.metadata


# --------------------------------------------------
# 6. Offline migration configuration
# --------------------------------------------------

def run_migrations_offline() -> None:

    """
    Run migrations without creating a database connection.

    Alembic generates SQL statements using the database URL.
    """

    url = database_url.render_as_string(
        hide_password=False
    )

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={
            "paramstyle": "named"
        },
        compare_type=True
    )

    with context.begin_transaction():
        context.run_migrations()


# --------------------------------------------------
# 7. Online migration configuration
# --------------------------------------------------

def run_migrations_online() -> None:

    """
    Run migrations using the existing SQLAlchemy engine.

    This connects directly to the CareEase MySQL database.
    """

    with engine.connect() as connection:

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True
        )

        with context.begin_transaction():
            context.run_migrations()


# --------------------------------------------------
# 8. Execute migration configuration
# --------------------------------------------------

if context.is_offline_mode():

    run_migrations_offline()

else:

    run_migrations_online()
