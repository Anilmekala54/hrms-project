"""Attendance rules and calculations.

Key ideas
- Times come from the server clock (now_utc), stored in UTC, shown in the company time zone.
- A "work date" is the calendar day in the company time zone.
- Breaks are unpaid: worked time = (check-out - check-in) - breaks.
- Statuses are calculated when asked for, from the stored times and the rules in settings,
  so changing a rule (e.g. the grace period) needs no data migration.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
import logging
from time import monotonic
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.core.config import WEEKDAYS, settings
from app.database import SessionLocal
from app.models import Attendance, AttendanceBreak, CompanySettings, Employee, Holiday, HolidayType, LeaveRequest, LeaveStatus
from app.models.enums import EmploymentStatus

# ------------------------------------------------------------------ statuses

PRESENT = "present"
LATE = "late"
EARLY_DEPARTURE = "early_departure"
MISSING_CHECKOUT = "missing_checkout"
ABSENT = "absent"
WORKING = "working"
ON_BREAK = "on_break"
NOT_CHECKED_IN = "not_checked_in"
WEEKLY_OFF = "weekly_off"
ON_LEAVE = "on_leave"
HOLIDAY = "holiday"          # public holiday: office closed

# Daily view: problems first (as in the design: "exceptions are listed first")
SORT_ORDER = [LATE, ABSENT, MISSING_CHECKOUT, EARLY_DEPARTURE, NOT_CHECKED_IN,
              ON_LEAVE, ON_BREAK, WORKING, PRESENT, HOLIDAY, WEEKLY_OFF]


# ------------------------------------------------------------------ rules and clock

@dataclass(frozen=True)
class Rules:
    tz: ZoneInfo
    start: time
    end: time
    grace_minutes: int
    min_work_minutes: int
    off_days: frozenset[int]  # weekday() numbers, Monday = 0

    def is_working_day(self, day: date) -> bool:
        return day.weekday() not in self.off_days

    def late_after(self, day: date) -> datetime:
        """Local time after which a check-in on `day` counts as late."""
        return datetime.combine(day, self.start, self.tz) + timedelta(minutes=self.grace_minutes)

    def day_end(self, day: date) -> datetime:
        return datetime.combine(day, self.end, self.tz)

    def as_dict(self) -> dict:
        return {
            "timezone": self.tz.key,
            "work_day_start": self.start.strftime("%H:%M"),
            "work_day_end": self.end.strftime("%H:%M"),
            "late_grace_minutes": self.grace_minutes,
            "min_work_hours": self.min_work_minutes / 60,
            "weekly_off_days": [WEEKDAYS[d] for d in sorted(self.off_days)],
        }


log = logging.getLogger("hrms")

# Rules are read from the company_settings row (Settings page) and kept for a short
# time, so every request doesn't hit the database. With several API workers, a saved
# change reaches the other workers within this many seconds; the worker that saved it
# calls reset_rules_cache() and uses it at once.
RULES_CACHE_SECONDS = 30
_rules_cache: tuple[float, Rules] | None = None


def _off_days(text: str) -> frozenset[int]:
    return frozenset(WEEKDAYS.index(d) for d in text.split(",") if d)


def rules_from(row: CompanySettings | None) -> Rules:
    """Rules from the settings row, or from the .env values when there is no row yet.
    The time zone always comes from .env."""
    tz = ZoneInfo(settings.attendance_timezone)
    if row is None:
        return Rules(
            tz=tz,
            start=time.fromisoformat(settings.work_day_start),
            end=time.fromisoformat(settings.work_day_end),
            grace_minutes=settings.late_grace_minutes,
            min_work_minutes=round(settings.min_work_hours * 60),
            off_days=_off_days(settings.weekly_off_days),
        )
    return Rules(
        tz=tz,
        start=row.work_day_start,
        end=row.work_day_end,
        grace_minutes=row.late_grace_minutes,
        min_work_minutes=round(float(row.min_work_hours) * 60),
        off_days=_off_days(row.weekly_off_days),
    )


def _load_rules() -> Rules:
    try:
        with SessionLocal() as session:
            row = session.scalar(select(CompanySettings).order_by(CompanySettings.id).limit(1))
            return rules_from(row)
    except SQLAlchemyError:
        # e.g. the migration hasn't been run yet: keep working with the .env values
        log.warning("Could not read company_settings; using the .env attendance rules")
        return rules_from(None)


def get_rules() -> Rules:
    global _rules_cache
    if _rules_cache is None or monotonic() - _rules_cache[0] > RULES_CACHE_SECONDS:
        _rules_cache = (monotonic(), _load_rules())
    return _rules_cache[1]


def reset_rules_cache() -> None:
    """Forget the cached rules (after Admin saves new settings, and between tests)."""
    global _rules_cache
    _rules_cache = None


def now_utc() -> datetime:
    """The only clock used (tests replace it). Naive UTC, whole seconds."""
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def to_local(moment: datetime | None) -> datetime | None:
    """Stored naive-UTC time -> aware time in the company zone (for responses)."""
    if moment is None:
        return None
    return moment.replace(tzinfo=timezone.utc).astimezone(get_rules().tz)


def local_now() -> datetime:
    return to_local(now_utc())


def local_today() -> date:
    return local_now().date()


# ------------------------------------------------------------------ calculations

def _minutes(seconds: float) -> int:
    return int(seconds // 60)


def break_seconds(record: Attendance, until: datetime) -> int:
    """Total break time; an open break counts up to `until` (naive UTC)."""
    total = 0
    for b in record.breaks:
        total += ((b.end_at or until) - b.start_at).total_seconds()
    return int(total)


def worked_seconds(record: Attendance, until: datetime) -> int:
    """Time worked so far (or in total, once checked out), breaks excluded."""
    end = record.check_out_at or until
    return max(0, int((end - record.check_in_at).total_seconds()) - break_seconds(record, end))


def is_early_departure(record: Attendance, half_day_leave: bool = False, holiday: bool = False) -> bool:
    """Fewer hours than required on a working day (half the minimum on a half-day leave)."""
    rules = get_rules()
    minimum = rules.min_work_minutes / 2 if half_day_leave else rules.min_work_minutes
    return (
        record.check_out_at is not None
        and not holiday
        and rules.is_working_day(record.work_date)
        and (record.worked_minutes or 0) < minimum
    )


def record_status(record: Attendance, today: date, half_day_leave: bool = False, holiday: bool = False) -> str:
    if record.check_out_at is None:
        if record.work_date != today:
            return MISSING_CHECKOUT  # an earlier day that was never closed
        if record.is_late:
            return LATE  # still working, but flag the late arrival for the admin
        return ON_BREAK if record.open_break else WORKING
    if record.is_late:
        return LATE
    if is_early_departure(record, half_day_leave, holiday):
        return EARLY_DEPARTURE
    return PRESENT


def no_record_status(day: date, today: date, now_local: datetime, holiday: str | None = None) -> str | None:
    """Status of a day without a check-in. None = don't list it (future day)."""
    rules = get_rules()
    if day > today:
        return None
    if holiday:
        return HOLIDAY
    if not rules.is_working_day(day):
        return WEEKLY_OFF
    if day == today and now_local < rules.day_end(day):
        return NOT_CHECKED_IN  # still time to come in
    return ABSENT


def day_row(record: Attendance | None, day: date, today: date, now: datetime, now_local: datetime,
            leave: str | None = None, holiday: str | None = None) -> dict | None:
    """One day for one employee, ready for the API.
    `leave` is "full", "half" or None; `holiday` is the public holiday's name or None."""
    if record is None:
        state = no_record_status(day, today, now_local, holiday)
        if state is None:
            return None
        if leave and state not in (WEEKLY_OFF, HOLIDAY):
            state = ON_LEAVE  # approved leave instead of absent / not checked in
        return {
            "date": day, "status": state, "check_in_at": None, "check_out_at": None,
            "worked_minutes": None, "break_minutes": 0, "is_late": False, "is_early_departure": False,
            "leave": leave if state == ON_LEAVE else None, "holiday": holiday,
        }
    open_day = record.check_out_at is None and record.work_date == today
    half = leave == "half"
    return {
        "date": day,
        "leave": None if holiday else leave,
        "holiday": holiday,
        "status": record_status(record, today, half, bool(holiday)),
        "check_in_at": to_local(record.check_in_at),
        "check_out_at": to_local(record.check_out_at),
        # live total while still working today; unknown for a missing check-out
        "worked_minutes": _minutes(worked_seconds(record, now)) if open_day else record.worked_minutes,
        "break_minutes": _minutes(break_seconds(record, now)) if open_day else record.break_minutes,
        "is_late": record.is_late,
        "is_early_departure": is_early_departure(record, half, bool(holiday)),
    }


# ------------------------------------------------------------------ employee actions

def _today_record(db: Session, employee: Employee) -> Attendance | None:
    return db.scalar(select(Attendance).where(
        Attendance.employee_id == employee.id, Attendance.work_date == local_today()
    ))


def _conflict(message: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, message)


def today_view(db: Session, employee: Employee) -> dict:
    """Everything the check-in card needs."""
    rules = get_rules()
    now = now_utc()
    today = local_today()
    record = _today_record(db, employee)

    leave = approved_leave(db, [employee.id], today, today).get((employee.id, today))
    holiday = public_holidays(db, today, today).get(today)
    if record is None:
        state = no_record_status(today, today, to_local(now), holiday)
        if leave and state not in (WEEKLY_OFF, HOLIDAY):
            state = ON_LEAVE
    elif record.check_out_at is None:
        state = ON_BREAK if record.open_break else WORKING
    else:
        state = "checked_out"

    open_break = record.open_break if record else None
    return {
        "date": today,
        "server_time": to_local(now),
        "status": state,
        "is_working_day": rules.is_working_day(today) and not holiday,
        "holiday": holiday,
        "check_in_at": to_local(record.check_in_at) if record else None,
        "check_out_at": to_local(record.check_out_at) if record else None,
        "worked_seconds": worked_seconds(record, now) if record else 0,
        "break_seconds": break_seconds(record, now) if record else 0,
        "on_break_since": to_local(open_break.start_at) if open_break else None,
        "is_late": record.is_late if record else False,
        "is_early_departure": is_early_departure(record, leave == "half", bool(holiday)) if record else False,
        "leave": leave,
        "breaks": [{"start_at": to_local(b.start_at), "end_at": to_local(b.end_at)} for b in (record.breaks if record else [])],
        "rules": rules.as_dict(),
    }


def check_in(db: Session, employee: Employee) -> dict:
    rules = get_rules()
    now = now_utc()
    today = local_today()
    existing = _today_record(db, employee)
    if existing:
        raise _conflict(f"You already checked in today at {to_local(existing.check_in_at):%H:%M}.")

    working_day = rules.is_working_day(today) and not public_holidays(db, today, today)
    late = working_day and to_local(now) > rules.late_after(today)
    db.add(Attendance(employee_id=employee.id, work_date=today, check_in_at=now, is_late=late))
    try:
        db.commit()
    except IntegrityError:  # two check-ins at the same moment (e.g. double click)
        db.rollback()
        raise _conflict("You already checked in today.") from None
    return today_view(db, employee)


def _open_record(db: Session, employee: Employee) -> Attendance:
    record = _today_record(db, employee)
    if record is None:
        raise _conflict("You have not checked in today.")
    if record.check_out_at is not None:
        raise _conflict("You already checked out today.")
    return record


def start_break(db: Session, employee: Employee) -> dict:
    record = _open_record(db, employee)
    if record.open_break:
        raise _conflict("You are already on a break.")
    record.breaks.append(AttendanceBreak(start_at=now_utc()))
    db.commit()
    return today_view(db, employee)


def end_break(db: Session, employee: Employee) -> dict:
    record = _open_record(db, employee)
    open_break = record.open_break
    if open_break is None:
        raise _conflict("You are not on a break.")
    open_break.end_at = now_utc()
    record.break_minutes = _minutes(break_seconds(record, now_utc()))
    db.commit()
    return today_view(db, employee)


def check_out(db: Session, employee: Employee) -> dict:
    record = _open_record(db, employee)
    now = now_utc()
    if record.open_break:  # checking out ends any break in progress
        record.open_break.end_at = now
    record.check_out_at = now
    record.break_minutes = _minutes(break_seconds(record, now))
    record.worked_minutes = _minutes(worked_seconds(record, now))
    db.commit()
    return today_view(db, employee)


# ------------------------------------------------------------------ history and reports

def parse_month(value: str | None) -> tuple[date, date]:
    """'2026-11' -> (1 Nov, 30 Nov). Default: the current month."""
    if not value:
        today = local_today()
        year, month = today.year, today.month
    else:
        try:
            year, month = (int(part) for part in value.split("-"))
            date(year, month, 1)
        except ValueError:
            raise HTTPException(422, "Use a month like 2026-11") from None
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def _records(db: Session, employee_ids: list[int], start: date, end: date) -> dict[tuple[int, date], Attendance]:
    if not employee_ids:
        return {}
    rows = db.scalars(select(Attendance).where(
        Attendance.employee_id.in_(employee_ids),
        Attendance.work_date >= start,
        Attendance.work_date <= end,
    )).all()
    return {(r.employee_id, r.work_date): r for r in rows}


def public_holidays(db: Session, start: date, end: date) -> dict[date, str]:
    """{day: holiday name} for public holidays in the range (optional holidays are working days)."""
    return dict(db.execute(select(Holiday.date, Holiday.name).where(
        Holiday.type == HolidayType.PUBLIC, Holiday.date >= start, Holiday.date <= end,
    )).all())


def working_days(start: date, end: date, holidays: dict[date, str] | set[date]) -> int:
    """Working days from start to end (inclusive), never counting future days:
    weekly off days and public holidays are skipped."""
    end = min(end, local_today())
    if end < start:
        return 0
    rules = get_rules()
    return sum(
        1 for i in range((end - start).days + 1)
        if rules.is_working_day(start + timedelta(days=i)) and (start + timedelta(days=i)) not in holidays
    )


def approved_leave(db: Session, employee_ids: list[int], start: date, end: date) -> dict[tuple[int, date], str]:
    """{(employee_id, day): "full" | "half"} for approved leave overlapping the range."""
    if not employee_ids:
        return {}
    result = {}
    for r in db.scalars(select(LeaveRequest).where(
        LeaveRequest.employee_id.in_(employee_ids),
        LeaveRequest.status == LeaveStatus.APPROVED,
        LeaveRequest.start_date <= end,
        LeaveRequest.end_date >= start,
    )):
        day = max(r.start_date, start)
        while day <= min(r.end_date, end):
            result[(r.employee_id, day)] = "half" if r.half_day else "full"
            day += timedelta(days=1)
    return result


def summarize_days(rows: list[dict]) -> dict:
    """Counts for a list of day rows (one person's month, or a team's day)."""
    count = lambda *states: sum(1 for r in rows if r["status"] in states)  # noqa: E731
    attended = [r for r in rows if r["check_in_at"] is not None]
    completed = [r["worked_minutes"] for r in attended if r["check_out_at"] is not None]
    return {
        "present": len(attended),  # days they came in (on time, late, early or still working)
        "late": count(LATE) + sum(1 for r in attended if r["is_late"] and r["status"] != LATE),
        "absent": count(ABSENT),
        "missing_checkout": count(MISSING_CHECKOUT),
        "early_departure": sum(1 for r in attended if r["is_early_departure"]),
        # approved leave days in these rows (a half day counts 0.5)
        "leave": sum(1 if r["leave"] == "full" else 0.5 for r in rows if r["leave"]),
        "avg_worked_minutes": round(sum(completed) / len(completed)) if completed else None,
    }


def my_history(db: Session, employee: Employee, start: date, end: date) -> dict:
    """An employee's own days in a date range, newest first, with a summary."""
    if end < start or (end - start).days > 62:
        raise HTTPException(422, "Choose a range of at most 62 days")
    now, today = now_utc(), local_today()
    now_local = to_local(now)
    records = _records(db, [employee.id], start, end)
    leaves = approved_leave(db, [employee.id], start, end)
    holidays = public_holidays(db, start, end)

    rows = []
    day = max(start, employee.joining_date)
    while day <= end:
        row = day_row(records.get((employee.id, day)), day, today, now, now_local,
                      leaves.get((employee.id, day)), holidays.get(day))
        if row and not (row["status"] == WEEKLY_OFF):
            rows.append(row)
        day += timedelta(days=1)
    rows.reverse()
    return {"start": start, "end": end, "timezone": get_rules().tz.key, "summary": summarize_days(rows), "days": rows}


def employee_month(db: Session, employee: Employee, start: date, end: date) -> dict:
    """One employee's attendance for a month, for Admin/HR.

    No new calculations: it reuses my_history, so the days and totals are exactly
    what the employee sees in "My Attendance". Works for deactivated employees too,
    so their history stays available.
    """
    history = my_history(db, employee, start, end)
    return {
        **history,
        "month": start.strftime("%Y-%m"),
        "employee": {
            **person_info(employee),
            "employment_status": employee.employment_status.value,
            "joining_date": employee.joining_date,
        },
    }


def _current_employees(db: Session, on_or_before: date, department_id: int | None):
    query = (
        select(Employee)
        .options(joinedload(Employee.department))
        .where(Employee.employment_status != EmploymentStatus.INACTIVE, Employee.joining_date <= on_or_before)
        .order_by(Employee.first_name, Employee.last_name)
    )
    if department_id:
        query = query.where(Employee.department_id == department_id)
    return db.scalars(query).unique().all()


def person_info(e: Employee) -> dict:
    return {
        "employee_id": e.id, "employee_code": e.employee_code, "full_name": e.full_name,
        "department": e.department.name, "designation": e.designation,
    }


def daily_report(db: Session, day: date, department_id: int | None) -> dict:
    """Everyone's attendance for one day, problems first."""
    today = local_today()
    if day > today:
        raise HTTPException(422, "Choose today or an earlier date")
    now = now_utc()
    now_local = to_local(now)
    employees = _current_employees(db, day, department_id)
    records = _records(db, [e.id for e in employees], day, day)
    leaves = approved_leave(db, [e.id for e in employees], day, day)
    holiday = public_holidays(db, day, day).get(day)

    rows = []
    for e in employees:
        row = day_row(records.get((e.id, day)), day, today, now, now_local, leaves.get((e.id, day)), holiday)
        rows.append({**person_info(e), **row})
    rows.sort(key=lambda r: (SORT_ORDER.index(r["status"]), r["full_name"]))

    counts = {state: 0 for state in SORT_ORDER}
    for r in rows:
        counts[r["status"]] += 1
    return {
        "date": day,
        "today": today,
        "is_working_day": get_rules().is_working_day(day) and not holiday,
        "holiday": holiday,
        "timezone": get_rules().tz.key,
        "counts": counts,
        "total": len(rows),
        "rows": rows,
    }


def monthly_days(db: Session, start: date, end: date, department_id: int | None) -> list[tuple[Employee, list[dict]]]:
    """Every employee in the monthly report with their day rows (oldest first).
    Used by the Monthly report and the all-employees Excel export, so both show the same days."""
    now, today = now_utc(), local_today()
    now_local = to_local(now)
    employees = _current_employees(db, end, department_id)
    records = _records(db, [e.id for e in employees], start, end)
    leaves = approved_leave(db, [e.id for e in employees], start, end)
    holidays = public_holidays(db, start, end)

    result = []
    for e in employees:
        days = []
        day = max(start, e.joining_date)
        while day <= end:
            row = day_row(records.get((e.id, day)), day, today, now, now_local,
                          leaves.get((e.id, day)), holidays.get(day))
            if row and row["status"] != WEEKLY_OFF:
                days.append(row)
            day += timedelta(days=1)
        result.append((e, days))
    return result


def monthly_report(db: Session, start: date, end: date, department_id: int | None) -> dict:
    """Per-employee totals for a month."""
    rows = [{**person_info(e), **summarize_days(days)} for e, days in monthly_days(db, start, end, department_id)]
    return {"start": start, "end": end, "current_month": local_today().strftime("%Y-%m"),
            "working_days_so_far": working_days(start, end, public_holidays(db, start, end)), "rows": rows}


def today_counts(db: Session) -> dict:
    """Small summary for the admin dashboard."""
    report = daily_report(db, local_today(), None)
    c = report["counts"]
    return {
        "date": report["date"],
        "is_working_day": report["is_working_day"],
        "holiday": report["holiday"],
        "total": report["total"],
        "checked_in": c[WORKING] + c[ON_BREAK] + c[PRESENT] + c[LATE] + c[EARLY_DEPARTURE],
        "late": c[LATE] + sum(1 for r in report["rows"] if r["is_late"] and r["status"] != LATE),
        "on_break": c[ON_BREAK],
        "not_checked_in": c[NOT_CHECKED_IN],
        "absent": c[ABSENT],
        "on_leave": c[ON_LEAVE],
    }
