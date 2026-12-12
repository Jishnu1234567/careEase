from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User


ADMIN_ROLES = ("admin", "administrator")
STAFF_ROLES = ("admin", "administrator", "receptionist", "doctor")


def list_staff_users(db: Session, limit: int = 100, offset: int = 0):
    return db.execute(
        select(User)
        .where(User.role.in_(STAFF_ROLES))
        .order_by(User.id)
        .limit(limit)
        .offset(offset)
    ).scalars().all()


def create_staff_user(db: Session, user_data: dict):
    email = str(user_data["email"]).strip().lower()
    if db.execute(select(User.id).where(User.email == email)).first() is not None:
        raise ValueError("Email address is already registered.")

    data = {**user_data, "email": email}
    password = data.pop("password")
    data["password_hash"] = hash_password(password)
    try:
        user = User(**data, is_active=True)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError as error:
        db.rollback()
        raise ValueError("Staff account could not be created due to duplicate information.") from error
    except Exception:
        db.rollback()
        raise


def update_user_status(db: Session, user_id: int, is_active: bool):
    user = db.execute(
        select(User).where(User.id == user_id).with_for_update()
    ).scalar_one_or_none()
    if user is None:
        raise ValueError("User not found.")

    if not is_active and user.role in ADMIN_ROLES and user.is_active:
        active_admin_count = db.execute(
            select(func.count(User.id)).where(
                User.role.in_(ADMIN_ROLES), User.is_active.is_(True)
            )
        ).scalar_one()
        if active_admin_count <= 1:
            raise ValueError("The last active administrator cannot be deactivated.")

    try:
        user.is_active = is_active
        db.commit()
        db.refresh(user)
        return user
    except Exception:
        db.rollback()
        raise
