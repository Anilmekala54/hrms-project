"""Reports for Admin / HR (the Reports page).

No new attendance rules live here: every number is built from the same day rows
as the Attendance page and the Excel exports (attendance_service.monthly_days and
summarize_days), so a report can never disagree with them.

Employee report: only reads the employees table. Two limits of today's data:
  - the database does not store when someone was deactivated, so "deactivated" is
    the current count (not "left in this range");
  - status is the current status (status history is not stored).

Attendance rate = present days / (present days + absent days)
  - "present" = the employee checked in that day (on time, late or leaving early)
  - leave days, public holidays, weekly offs and future days are not counted,
    so approved leave never lowers anyone's rate.
"""

from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Employee
from app.models.enums import EmploymentStatus, EmploymentType
from app.services import attendance_service

MAX_RANGE_DAYS = 92  # about one quarter; keeps the report fast
COUNTED = ("present", "absent", "late", "early_departure", "missing_checkout", "leave")


def parse_range(start: date | None, end: date | None) -> tuple[date, date]:
    """Default: this month. Both dates are included."""
    if start is None and end is None:
        return attendance_service.parse_month(None)
    if start is None or end is None:
        raise HTTPException(422, "Choose both a start and an end date")
    if end < start:
        raise HTTPException(422, "The end date can't be before the start date")
    if (end - start).days + 1 > MAX_RANGE_DAYS:
        raise HTTPException(422, f"Choose a range of at most {MAX_RANGE_DAYS} days")
    return start, end


def attendance_rate(present: float, absent: float) -> float | None:
    """Percent with one decimal, or None when nobody was expected in yet."""
    expected = present + absent
    return round(present / expected * 100, 1) if expected else None


def _empty_totals() -> dict:
    return {"employees": 0, **{key: 0 for key in COUNTED}}


def _add(totals: dict, summary: dict) -> None:
    totals["employees"] += 1
    for key in COUNTED:
        totals[key] += summary[key]


def _finish(totals: dict) -> dict:
    return {**totals, "attendance_rate": attendance_rate(totals["present"], totals["absent"])}


def attendance_report(db, start: date, end: date, department_id: int | None) -> dict:
    """Company (or one department) totals plus one row per department."""
    overall = _empty_totals()
    by_department: dict[int, dict] = {}

    for employee, days in attendance_service.monthly_days(db, start, end, department_id):
        summary = attendance_service.summarize_days(days)
        _add(overall, summary)
        dept = employee.department
        row = by_department.setdefault(dept.id, {"department_id": dept.id, "department": dept.name, **_empty_totals()})
        _add(row, summary)

    holidays = attendance_service.public_holidays(db, start, end)
    return {
        "start": start,
        "end": end,
        "working_days": attendance_service.working_days(start, end, holidays),
        "summary": _finish(overall),
        "departments": sorted((_finish(r) for r in by_department.values()), key=lambda r: r["department"].lower()),
    }


# ------------------------------------------------------------------ employee report

def _empty_people() -> dict:
    return {"headcount": 0, "joined": 0, "probation": 0, "notice": 0, "deactivated": 0}


def employee_report(db: Session, start: date, end: date, department_id: int | None) -> dict:
    """Headcount, joiners, probation / notice and employment types for a date range.

    - headcount: joined on or before `end` and not deactivated
    - joined: joining date inside the range (anyone, even if deactivated since)
    - probation / notice / by_type: counted among the headcount
    - deactivated: deactivated now (joined on or before `end`)
    """
    query = (
        select(Employee)
        .options(joinedload(Employee.department))
        .where(Employee.joining_date <= end)
        .order_by(Employee.joining_date, Employee.first_name, Employee.last_name)
    )
    if department_id:
        query = query.where(Employee.department_id == department_id)
    employees = db.scalars(query).unique().all()

    overall = _empty_people()
    by_type = {t.value: 0 for t in EmploymentType}
    by_department: dict[int, dict] = {}
    joiners = []

    for e in employees:
        dept = by_department.setdefault(
            e.department_id, {"department_id": e.department_id, "department": e.department.name, **_empty_people()})
        for totals in (overall, dept):
            if e.employment_status == EmploymentStatus.INACTIVE:
                totals["deactivated"] += 1
            else:
                totals["headcount"] += 1
                if e.employment_status == EmploymentStatus.PROBATION:
                    totals["probation"] += 1
                elif e.employment_status == EmploymentStatus.NOTICE:
                    totals["notice"] += 1
            if e.joining_date >= start:
                totals["joined"] += 1
        if e.employment_status != EmploymentStatus.INACTIVE:
            by_type[e.employment_type.value] += 1
        if e.joining_date >= start:
            joiners.append({
                **attendance_service.person_info(e),
                "joining_date": e.joining_date,
                "employment_status": e.employment_status.value,
                "employment_type": e.employment_type.value,
            })

    return {
        "start": start,
        "end": end,
        "summary": overall,
        "by_type": [{"employment_type": key, "headcount": count} for key, count in by_type.items()],
        "departments": sorted(by_department.values(), key=lambda r: r["department"].lower()),
        "joiners": joiners,
    }
