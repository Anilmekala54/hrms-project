"""Add the sample holidays from the HRMS design.

    python -m scripts.seed_holidays

Safe to run more than once: dates that already have a holiday are skipped.
Edit the list to your company's real holiday calendar, or add holidays on the
Holidays page instead.
"""

from datetime import date

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Holiday, HolidayType

HOLIDAYS = [
    (date(2026, 12, 25), "Christmas Day", HolidayType.PUBLIC),
    (date(2027, 1, 1), "New Year's Day", HolidayType.PUBLIC),
    (date(2027, 1, 14), "Makar Sankranti", HolidayType.OPTIONAL),
    (date(2027, 1, 26), "Republic Day", HolidayType.PUBLIC),
    (date(2027, 8, 15), "Independence Day", HolidayType.PUBLIC),
]


def main() -> None:
    with SessionLocal() as db:
        added = 0
        for day, name, kind in HOLIDAYS:
            if db.scalar(select(Holiday.id).where(Holiday.date == day)):
                print(f"  skip  {day:%d %b %Y} {name} (a holiday already exists on this date)")
                continue
            db.add(Holiday(date=day, name=name, type=kind))
            added += 1
            print(f"  add   {day:%d %b %Y} {name} ({kind.value})")
        db.commit()
        print(f"Done. {added} holiday(s) added.")


if __name__ == "__main__":
    main()
