"""Settings page: working hours and attendance policy.

The values live in the single company_settings row (created by the migration from
the .env values). Saving takes effect at once on this API worker and within
RULES_CACHE_SECONDS on the others.

Note for Admin (also shown on the page): "late" is saved on each record at check-in,
so past late marks don't change. Early departures and weekly off days are worked out
when a report is viewed, so changing them also changes past days in reports.
"""

from datetime import datetime, time, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CompanySettings, User
from app.services import attendance_service
from app.services.employee_service import field_error


def _row(db: Session) -> CompanySettings | None:
    return db.scalar(select(CompanySettings).order_by(CompanySettings.id).limit(1))


def _out(row: CompanySettings | None) -> dict:
    rules = attendance_service.rules_from(row)
    data = rules.as_dict()
    decider = row.updated_by if row else None
    return {
        "timezone": data["timezone"],
        "work_day_start": data["work_day_start"],
        "work_day_end": data["work_day_end"],
        "late_grace_minutes": data["late_grace_minutes"],
        "min_work_hours": data["min_work_hours"],
        "weekly_off_days": data["weekly_off_days"],
        # The migration's row has updated_by_id = NULL: those are still the .env defaults
        "updated_at": row.updated_at if row and row.updated_by_id else None,
        "updated_by_name": (decider.employee.full_name if decider.employee else decider.email) if decider else None,
    }


def get_working_hours(db: Session) -> dict:
    return _out(_row(db))


def update_working_hours(db: Session, data, acting_user: User) -> dict:
    start, end = time.fromisoformat(data.work_day_start), time.fromisoformat(data.work_day_end)
    errors = {}
    if end <= start:
        errors["work_day_end"] = "The work day must end after it starts."
    else:
        day_hours = (datetime.combine(datetime.min, end) - datetime.combine(datetime.min, start)).seconds / 3600
        if data.min_work_hours > day_hours:
            errors["min_work_hours"] = f"Can't be more than the work day ({day_hours:g} hours)."
        if data.late_grace_minutes >= day_hours * 60:
            errors["late_grace_minutes"] = "The grace time must be shorter than the work day."
    if errors:
        raise field_error(422, f"Fix {len(errors)} field{'s' if len(errors) > 1 else ''} to continue", errors)

    row = _row(db)
    if row is None:  # e.g. created by tests without the migration
        row = CompanySettings()
        db.add(row)
    row.work_day_start = start
    row.work_day_end = end
    row.late_grace_minutes = data.late_grace_minutes
    row.min_work_hours = Decimal(str(data.min_work_hours))
    row.weekly_off_days = ",".join(data.weekly_off_days)
    row.updated_by_id = acting_user.id
    row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    db.commit()
    db.refresh(row)
    attendance_service.reset_rules_cache()   # use the new rules right away
    return _out(row)
