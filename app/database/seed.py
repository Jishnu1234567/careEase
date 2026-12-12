from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models.department import Department


# Sample hospital departments
departments = [
    {
        "name": "General Medicine",
        "description": "Diagnosis and treatment of general health conditions."
    },
    {
        "name": "Cardiology",
        "description": "Diagnosis and treatment of heart-related diseases."
    },
    {
        "name": "Dermatology",
        "description": "Treatment of skin, hair and nail conditions."
    },
    {
        "name": "Orthopedics",
        "description": "Treatment of bone, joint and muscle conditions."
    },
    {
        "name": "Pediatrics",
        "description": "Medical care for infants, children and adolescents."
    }
]


def seed_departments():

    db = SessionLocal()

    try:

        for department_data in departments:

            # Check whether department already exists
            existing_department = db.scalar(
                select(Department).where(
                    Department.name == department_data["name"]
                )
            )

            if existing_department:

                print(
                    f"Already exists: {department_data['name']}"
                )

                continue

            # Create a new department
            new_department = Department(
                name=department_data["name"],
                description=department_data["description"]
            )

            db.add(new_department)

            print(
                f"Added: {department_data['name']}"
            )

        # Save all changes to MySQL
        db.commit()

        print("\nDepartment seeding completed successfully!")

    except Exception as error:

        db.rollback()

        print("Error inserting departments:", error)

    finally:

        db.close()


if __name__ == "__main__":

    seed_departments()