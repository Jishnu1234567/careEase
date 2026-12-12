from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.patient import Patient

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)


def get_user_by_email(db: Session, email: str):
    """
    Retrieve a user using their email address.
    """

    statement = select(User).where(
        User.email == email.strip().lower()
    )

    return db.execute(statement).scalars().first()


def email_exists(db: Session, email: str) -> bool:
    """
    Check whether an email address is already registered.
    """

    return get_user_by_email(db, email) is not None


def register_patient(
    db: Session,
    full_name: str,
    email: str,
    phone: str,
    password: str
):
    """
    Register a new patient account and create its patient profile.
    """

    normalized_email = email.strip().lower()

    if email_exists(db, normalized_email):
        raise ValueError("Email address is already registered.")

    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")

    if not full_name.strip():
        raise ValueError("Full name is required.")

    try:
        # Hash the password before storing it
        hashed_password = hash_password(password)

        # Create user account
        user = User(
            full_name=full_name.strip(),
            email=normalized_email,
            phone=phone,
            password_hash=hashed_password,
            role="patient",
            is_active=True
        )

        db.add(user)

        # Get the generated user ID
        db.flush()

        # Create corresponding patient profile
        patient = Patient(
            user_id=user.id
        )

        db.add(patient)

        db.commit()
        db.refresh(user)

        return user

    except Exception:
        db.rollback()
        raise


def authenticate_user(
    db: Session,
    email: str,
    password: str
):
    """
    Verify user login credentials.
    """

    user = get_user_by_email(db, email)

    if not user:
        return None

    if not user.is_active:
        return None

    if not verify_password(password, user.password_hash):
        return None

    return user


def login_user(
    db: Session,
    email: str,
    password: str
):
    """
    Authenticate user and generate an access token.
    """

    user = authenticate_user(db, email, password)

    if not user:
        return None

    access_token = create_access_token({
        "sub": str(user.id),
        "role": user.role
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role
    }


def change_user_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
):
    if not verify_password(current_password, user.password_hash):
        raise ValueError("Current password is incorrect.")
    if verify_password(new_password, user.password_hash):
        raise ValueError("Choose a password different from the current password.")
    try:
        user.password_hash = hash_password(new_password)
        db.commit()
    except Exception:
        db.rollback()
        raise
