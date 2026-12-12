"""Interactively bootstrap the first CareEase administrator account."""

from getpass import getpass

from pydantic import EmailStr, TypeAdapter
from sqlalchemy import select

from app.core.security import hash_password
from app.database.connection import SessionLocal
from app.models.user import User


def main():
    full_name = input("Administrator full name: ").strip()
    email = TypeAdapter(EmailStr).validate_python(input("Administrator email: ").strip()).lower()
    password = getpass("Administrator password (minimum 12 characters): ")
    confirmation = getpass("Confirm password: ")

    if len(full_name) < 3:
        raise SystemExit("Full name must contain at least 3 characters.")
    if len(password) < 12:
        raise SystemExit("Password must contain at least 12 characters.")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    db = SessionLocal()
    try:
        existing_admin = db.execute(
            select(User.id).where(
                User.role.in_(("admin", "administrator")),
                User.is_active.is_(True),
            )
        ).first()
        if existing_admin is not None:
            raise SystemExit("An active administrator already exists.")

        existing_user = db.execute(
            select(User.id).where(User.email == email)
        ).first()
        if existing_user is not None:
            raise SystemExit("That email is already attached to another account.")

        admin = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print(f"Administrator account created for {email}.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
