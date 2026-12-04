"""Add a starter set of designations (the ones in the HRMS design).

    python -m scripts.seed_designations

Safe to run more than once: existing designations are skipped, and so are
designations whose department does not exist. Edit the list to match your company,
or add designations later from the Designations page.
"""

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Department, Designation

DESIGNATIONS = [
    # (title, department name, level)
    ("Software Engineer", "Engineering", "L2"),
    ("Senior Engineer", "Engineering", "L3"),
    ("QA Engineer", "Engineering", "L2"),
    ("Sales Executive", "Sales", "L1"),
    ("Support Executive", "Customer Support", "L1"),
    ("Accountant", "Finance", "L2"),
    ("HR Executive", "HR", "L2"),
    ("Content Lead", "Marketing", "L3"),
]


def main() -> None:
    with SessionLocal() as db:
        added = 0
        for title, department_name, level in DESIGNATIONS:
            department = db.scalar(select(Department).where(Department.name == department_name))
            if department is None:
                print(f"  skip  {title} (no department named {department_name})")
                continue
            exists = db.scalar(select(Designation.id).where(
                Designation.department_id == department.id, Designation.title == title
            ))
            if exists:
                print(f"  skip  {title} in {department_name} (already exists)")
                continue
            db.add(Designation(title=title, department_id=department.id, level=level))
            added += 1
            print(f"  add   {title} ({department_name}, {level})")
        db.commit()
        print(f"Done. {added} designation(s) added.")


if __name__ == "__main__":
    main()
