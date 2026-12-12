from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.department import Department


# ==========================================
# CREATE DEPARTMENT
# ==========================================

def create_department(
    db: Session,
    name: str,
    description: str = None
):
    """
    Create a new hospital department.
    """

    normalized_name = name.strip()

    if not normalized_name:
        raise ValueError("Department name is required.")

    # Check duplicate department
    statement = select(Department).where(
        Department.name.ilike(normalized_name)
    )

    existing_department = db.execute(
        statement
    ).scalars().first()

    if existing_department:
        raise ValueError("Department already exists.")

    try:

        department = Department(
            name=normalized_name,
            description=description,
            is_active=True
        )

        db.add(department)

        db.commit()

        db.refresh(department)

        return department

    except IntegrityError:

        db.rollback()

        raise ValueError("Department already exists.")

    except Exception:

        db.rollback()

        raise


# ==========================================
# GET ALL DEPARTMENTS
# ==========================================

def get_departments(
    db: Session,
    active_only: bool = False
):
    """
    Retrieve all hospital departments.
    """

    statement = select(Department).order_by(
        Department.id
    )

    if active_only:

        statement = statement.where(
            Department.is_active == True
        )

    return db.execute(
        statement
    ).scalars().all()


# ==========================================
# GET DEPARTMENT BY ID
# ==========================================

def get_department_by_id(
    db: Session,
    department_id: int
):
    """
    Retrieve a department using its ID.
    """

    return db.get(
        Department,
        department_id
    )


# ==========================================
# UPDATE DEPARTMENT
# ==========================================

def update_department(
    db: Session,
    department_id: int,
    update_data: dict
):
    """
    Update department information.
    """

    department = get_department_by_id(
        db,
        department_id
    )

    if not department:
        raise ValueError("Department not found.")

    name = update_data.get("name")

    if name is not None:

        normalized_name = name.strip()

        if not normalized_name:
            raise ValueError("Department name cannot be empty.")

        statement = select(Department).where(
            Department.name.ilike(normalized_name),
            Department.id != department_id
        )

        existing_department = db.execute(
            statement
        ).scalars().first()

        if existing_department:
            raise ValueError("Department name already exists.")

        department.name = normalized_name

    if "description" in update_data:

        department.description = update_data["description"]

    try:

        db.commit()

        db.refresh(department)

        return department

    except IntegrityError:

        db.rollback()

        raise ValueError("Department name already exists.")

    except Exception:

        db.rollback()

        raise


# ==========================================
# UPDATE DEPARTMENT STATUS
# ==========================================

def update_department_status(
    db: Session,
    department_id: int,
    is_active: bool
):
    """
    Activate or deactivate a department.
    """

    department = get_department_by_id(
        db,
        department_id
    )

    if not department:
        raise ValueError("Department not found.")

    department.is_active = is_active

    db.commit()

    db.refresh(department)

    return department