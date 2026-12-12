from sqlalchemy import select, or_
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError

from app.models.doctor import Doctor
from app.models.user import User
from app.models.department import Department
from app.models.doctor_schedule import DoctorSchedule


# ==========================================
# CREATE DOCTOR
# ==========================================

def create_doctor(db: Session, doctor_data: dict):
    """
    Register a doctor using an existing doctor user account.
    """

    user_id = doctor_data.get("user_id")
    department_id = doctor_data.get("department_id")
    registration_number = doctor_data.get(
        "medical_registration_number"
    )

    # Validate user account
    user = db.get(User, user_id)

    if not user:
        raise ValueError("User account not found.")

    if user.role != "doctor":
        raise ValueError("User account must have doctor role.")

    if not user.is_active:
        raise ValueError("User account is inactive.")

    # Check whether user is already registered as a doctor
    existing_doctor = db.execute(
        select(Doctor).where(Doctor.user_id == user_id)
    ).scalars().first()

    if existing_doctor:
        raise ValueError("This user is already registered as a doctor.")

    # Validate department
    department = db.get(Department, department_id)

    if not department:
        raise ValueError("Department not found.")

    if not department.is_active:
        raise ValueError("Selected department is inactive.")

    # Check medical registration number
    if registration_number:
        existing_registration = db.execute(
            select(Doctor).where(
                Doctor.medical_registration_number == registration_number
            )
        ).scalars().first()

        if existing_registration:
            raise ValueError(
                "Medical registration number already exists."
            )

    try:
        doctor = Doctor(**doctor_data)

        db.add(doctor)
        db.commit()
        db.refresh(doctor)

        return doctor

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "Doctor registration failed due to duplicate information."
        )

    except Exception:
        db.rollback()
        raise


# ==========================================
# GET ALL ACTIVE DOCTORS
# ==========================================

def get_all_doctors(db: Session, active_only: bool = True):
    """
    Retrieve all active doctors with user and department details.
    """

    statement = (
        select(Doctor)
        .options(
            joinedload(Doctor.user),
            joinedload(Doctor.department)
        )
        .order_by(Doctor.id)
    )

    if active_only:
        statement = statement.where(Doctor.is_active.is_(True))

    return db.execute(statement).scalars().all()


# ==========================================
# GET DOCTORS BY DEPARTMENT
# ==========================================

def get_doctors_by_department(
    db: Session,
    department_id: int
):
    """
    Retrieve active doctors belonging to a department.
    """

    statement = (
        select(Doctor)
        .options(
            joinedload(Doctor.user),
            joinedload(Doctor.department)
        )
        .where(
            Doctor.department_id == department_id,
            Doctor.is_active.is_(True)
        )
        .order_by(Doctor.id)
    )

    return db.execute(statement).scalars().all()


# ==========================================
# SEARCH DOCTORS
# ==========================================

def search_doctors(db: Session, search_term: str):
    """
    Search doctors by name or specialization.
    """

    search_pattern = f"%{search_term.strip()}%"

    statement = (
        select(Doctor)
        .join(Doctor.user)
        .options(
            joinedload(Doctor.user),
            joinedload(Doctor.department)
        )
        .where(
            Doctor.is_active.is_(True),
            or_(
                User.full_name.ilike(search_pattern),
                Doctor.specialization.ilike(search_pattern)
            )
        )
        .order_by(Doctor.id)
    )

    return db.execute(statement).scalars().all()


# ==========================================
# GET DOCTOR BY ID
# ==========================================

def get_doctor_by_id(db: Session, doctor_id: int):
    """
    Retrieve one active doctor using doctor ID.
    """

    statement = (
        select(Doctor)
        .options(
            joinedload(Doctor.user),
            joinedload(Doctor.department)
        )
        .where(
            Doctor.id == doctor_id,
            Doctor.is_active.is_(True)
        )
    )

    return db.execute(statement).scalars().first()


# ==========================================
# UPDATE DOCTOR PROFILE
# ==========================================

def update_doctor(
    db: Session,
    doctor_id: int,
    update_data: dict
):
    """
    Update doctor professional information.
    """

    doctor = db.get(Doctor, doctor_id)

    if not doctor:
        raise ValueError("Doctor not found.")

    # Validate department if changed
    department_id = update_data.get("department_id")

    if department_id is not None:
        department = db.get(Department, department_id)

        if not department:
            raise ValueError("Department not found.")

        if not department.is_active:
            raise ValueError("Selected department is inactive.")

    # Validate medical registration number
    registration_number = update_data.get(
        "medical_registration_number"
    )

    if registration_number:
        existing_registration = db.execute(
            select(Doctor).where(
                Doctor.medical_registration_number == registration_number,
                Doctor.id != doctor_id
            )
        ).scalars().first()

        if existing_registration:
            raise ValueError(
                "Medical registration number already exists."
            )

    try:
        for field, value in update_data.items():
            setattr(doctor, field, value)

        db.commit()
        db.refresh(doctor)

        return doctor

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "Doctor update failed due to duplicate information."
        )

    except Exception:
        db.rollback()
        raise


# ==========================================
# UPDATE DOCTOR STATUS
# ==========================================

def update_doctor_status(
    db: Session,
    doctor_id: int,
    is_active: bool
):
    """
    Activate or deactivate a doctor.
    """

    doctor = db.get(Doctor, doctor_id)

    if not doctor:
        raise ValueError("Doctor not found.")

    doctor.is_active = is_active

    db.commit()
    db.refresh(doctor)

    return doctor


# ==========================================
# GET DOCTOR SCHEDULE
# ==========================================

def get_doctor_schedule(db: Session, doctor_id: int):
    """
    Retrieve the active weekly schedule of a doctor.
    """

    statement = (
        select(DoctorSchedule)
        .where(
            DoctorSchedule.doctor_id == doctor_id,
            DoctorSchedule.is_active.is_(True)
        )
        .order_by(DoctorSchedule.day_of_week)
    )

    return db.execute(statement).scalars().all()
