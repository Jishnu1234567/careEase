from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.patient import Patient
from app.models.user import User


def create_patient_profile(
    db: Session,
    user_id: int,
    date_of_birth=None,
    gender=None,
    blood_group=None,
    address=None,
    emergency_contact_name=None,
    emergency_contact_phone=None
):
    """
    Create a patient profile linked to an existing user account.
    """

    # Check whether the user exists
    user = db.get(User, user_id)

    if not user:
        raise ValueError("User does not exist.")

    if user.role != "patient":
        raise ValueError("The selected user is not a patient.")

    # Check whether a patient profile already exists
    existing_patient = db.execute(
        select(Patient).where(Patient.user_id == user_id)
    ).scalars().first()

    if existing_patient:
        raise ValueError("Patient profile already exists.")

    # Create patient profile
    patient = Patient(
        user_id=user_id,
        date_of_birth=date_of_birth,
        gender=gender,
        blood_group=blood_group,
        address=address,
        emergency_contact_name=emergency_contact_name,
        emergency_contact_phone=emergency_contact_phone
    )

    try:
        db.add(patient)
        db.commit()
        db.refresh(patient)

        return patient

    except Exception:
        db.rollback()
        raise


def get_patient_by_id(db: Session, patient_id: int):
    """
    Retrieve a patient using patient ID.
    """

    statement = (
        select(Patient)
        .options(joinedload(Patient.user))
        .where(Patient.id == patient_id)
    )

    return db.execute(statement).scalars().first()


def get_patient_by_user_id(db: Session, user_id: int):
    """
    Retrieve a patient using their user account ID.
    """

    statement = (
        select(Patient)
        .options(joinedload(Patient.user))
        .where(Patient.user_id == user_id)
    )

    return db.execute(statement).scalars().first()


def search_patients(db: Session, search_term=None, limit=50, offset=0):
    """Search patient records for authorized operational staff."""
    statement = (
        select(Patient)
        .join(Patient.user)
        .options(joinedload(Patient.user))
        .order_by(Patient.id)
        .limit(limit)
        .offset(offset)
    )
    if search_term and search_term.strip():
        pattern = f"%{search_term.strip()}%"
        statement = statement.where(
            or_(
                User.full_name.ilike(pattern),
                User.email.ilike(pattern),
                User.phone.ilike(pattern),
            )
        )
    return db.execute(statement).scalars().all()


def update_patient_profile(
    db: Session,
    patient_id: int,
    date_of_birth=None,
    gender=None,
    blood_group=None,
    address=None,
    emergency_contact_name=None,
    emergency_contact_phone=None
):
    """
    Update patient profile information.

    Only provided values are updated.
    """

    patient = db.get(Patient, patient_id)

    if not patient:
        raise ValueError("Patient not found.")

    update_data = {
        "date_of_birth": date_of_birth,
        "gender": gender,
        "blood_group": blood_group,
        "address": address,
        "emergency_contact_name": emergency_contact_name,
        "emergency_contact_phone": emergency_contact_phone
    }

    try:
        for field, value in update_data.items():
            if value is not None:
                setattr(patient, field, value)

        db.commit()
        db.refresh(patient)

        return patient

    except Exception:
        db.rollback()
        raise


def update_patient_fields(db: Session, patient_id: int, update_data: dict):
    """Update only explicitly supplied fields, including clearing nullable fields."""
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise ValueError("Patient not found.")
    try:
        for field, value in update_data.items():
            setattr(patient, field, value)
        db.commit()
        db.refresh(patient)
        return patient
    except Exception:
        db.rollback()
        raise


def patient_exists(db: Session, patient_id: int) -> bool:
    """
    Check whether a patient exists using patient ID.
    """

    patient = db.get(Patient, patient_id)

    return patient is not None
