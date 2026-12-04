"""Add a starter set of departments (the ones in the HRMS design).

    python -m scripts.seed_departments

Safe to run more than once: existing departments are skipped.
Edit the list below to match your company, or add departments later
through the API / UI instead.
"""

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Department

DEPARTMENTS = [
    ("Engineering", "ENG"),
    ("Sales", "SALES"),
    ("Operations", "OPS"),
    ("Customer Support", "CS"),
    ("Finance", "FIN"),
    ("HR", "HR"),
    ("Marketing", "MKT"),
]


def main() -> None:
    with SessionLocal() as db:
        added = 0
        for name, code in DEPARTMENTS:
            if db.scalar(select(Department.id).where(Department.name == name)):
                print(f"  skip  {name} (already exists)")
                continue
            db.add(Department(name=name, code=code))
            added += 1
            print(f"  add   {name}")
        db.commit()
        print(f"Done. {added} department(s) added.")


if __name__ == "__main__":
    main()
