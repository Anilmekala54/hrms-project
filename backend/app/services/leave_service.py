"""Leave rules: day counting, yearly balances, requests and decisions.

- Days are working days in the range: weekly off days (e.g. Sat/Sun) and public
  holidays are not counted.
  A half day is 0.5 and only allowed for a single date.
- Balance for a year = allowance - approved days - pending days. Pending days are
  "reserved" so nobody can request more than they have while waiting for approval.
- A request must fit in one calendar year (allowances are per calendar year).
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Employee, LeaveRequest, LeaveStatus, LeaveType, User
from app.models.enums import UserRole
from app.services.attendance_service import get_rules, local_today, public_holidays
from app.services.employee_service import field_error

DEFAULT_LEAVE_TYPES = [
    ("casual", "Casual leave", 12),
    ("sick", "Sick leave", 8),
    ("paid", "Paid leave", 18),
]
MAX_DAYS_IN_PAST = 60        # e.g. sick leave applied for after coming back
MAX_DAYS_AHEAD = 365
ACTIVE = (LeaveStatus.PENDING, LeaveStatus.APPROVED)


# ------------------------------------------------------------------ counting and balances

def count_days(start: date, end: date, half_day: bool, holidays: set[date] | frozenset = frozenset()) -> Decimal:
    """Working days in the range: weekly off days and public holidays are not counted."""
    rules = get_rules()

    def working(day: date) -> bool:
        return rules.is_working_day(day) and day not in holidays

    if half_day:
        return Decimal("0.5") if working(start) else Decimal("0")
    return Decimal(sum(1 for i in range((end - start).days + 1) if working(start + timedelta(days=i))))


def _days_by_status(db: Session, employee_id: int, year: int, exclude_id: int | None = None) -> dict:
    """{(leave_type_id, status): days} for requests starting in `year`."""
    query = (
        select(LeaveRequest.leave_type_id, LeaveRequest.status, func.sum(LeaveRequest.days))
        .where(
            LeaveRequest.employee_id == employee_id,
            LeaveRequest.status.in_(ACTIVE),
            LeaveRequest.start_date >= date(year, 1, 1),
            LeaveRequest.start_date <= date(year, 12, 31),
        )
        .group_by(LeaveRequest.leave_type_id, LeaveRequest.status)
    )
    if exclude_id:
        query = query.where(LeaveRequest.id != exclude_id)
    return {(type_id, state): days or Decimal(0) for type_id, state, days in db.execute(query).all()}


def balances(db: Session, employee: Employee, year: int | None = None) -> dict:
    year = year or local_today().year
    used = _days_by_status(db, employee.id, year)
    rows = []
    for leave_type in db.scalars(select(LeaveType).where(LeaveType.is_active.is_(True)).order_by(LeaveType.id)):
        approved = used.get((leave_type.id, LeaveStatus.APPROVED), Decimal(0))
        pending = used.get((leave_type.id, LeaveStatus.PENDING), Decimal(0))
        rows.append({
            "leave_type": leave_type,
            "allowance": leave_type.days_per_year,
            "used": approved,
            "pending": pending,
            "available": Decimal(leave_type.days_per_year) - approved - pending,
        })
    return {"year": year, "balances": rows}


def _available(db: Session, employee_id: int, leave_type: LeaveType, year: int, exclude_id: int | None = None,
               count_pending: bool = True) -> Decimal:
    used = _days_by_status(db, employee_id, year, exclude_id)
    taken = used.get((leave_type.id, LeaveStatus.APPROVED), Decimal(0))
    if count_pending:
        taken += used.get((leave_type.id, LeaveStatus.PENDING), Decimal(0))
    return Decimal(leave_type.days_per_year) - taken


# ------------------------------------------------------------------ validation shared by preview and submit

def _get_type(db: Session, leave_type_id: int) -> LeaveType:
    leave_type = db.get(LeaveType, leave_type_id)
    if leave_type is None or not leave_type.is_active:
        raise field_error(422, "Fix 1 field to continue", {"leave_type_id": "Choose a leave type."})
    return leave_type


def _check_dates(db: Session, start: date, end: date, half_day: bool) -> Decimal:
    today = local_today()
    errors = {}
    if end < start:
        errors["end_date"] = "End date can't be before the start date."
    elif start.year != end.year:
        errors["end_date"] = "Split leave that crosses into a new year into two requests."
    if half_day and start != end:
        errors["half_day"] = "A half day is for a single date only."
    if start < today - timedelta(days=MAX_DAYS_IN_PAST):
        errors["start_date"] = f"Leave can be applied for up to {MAX_DAYS_IN_PAST} days back."
    if end > today + timedelta(days=MAX_DAYS_AHEAD):
        errors["end_date"] = "Leave can be applied for up to a year ahead."
    if errors:
        raise field_error(422, f"Fix {len(errors)} field{'s' if len(errors) > 1 else ''} to continue", errors)

    days = count_days(start, end, half_day, set(public_holidays(db, start, end)))
    if days == 0:
        raise field_error(422, "Fix 1 field to continue",
                          {"start_date": "These dates are weekly off days or public holidays, so no leave is needed."})
    return days


def preview(db: Session, employee: Employee, leave_type_id: int, start: date, end: date, half_day: bool) -> dict:
    """What the side card on Apply for Leave shows: days in this request and what's left."""
    leave_type = _get_type(db, leave_type_id)
    days = _check_dates(db, start, end, half_day)
    available = _available(db, employee.id, leave_type, start.year)
    return {"days": days, "available": available, "left_after": available - days}


# ------------------------------------------------------------------ employee actions

def create_request(db: Session, employee: Employee, data) -> LeaveRequest:
    leave_type = _get_type(db, data.leave_type_id)
    days = _check_dates(db, data.start_date, data.end_date, data.half_day)

    overlap = db.scalar(select(LeaveRequest).where(
        LeaveRequest.employee_id == employee.id,
        LeaveRequest.status.in_(ACTIVE),
        LeaveRequest.start_date <= data.end_date,
        LeaveRequest.end_date >= data.start_date,
    ))
    if overlap:
        raise field_error(409, "Fix 1 field to continue", {
            "start_date": f"You already have {overlap.status.value} leave from "
                          f"{overlap.start_date:%d %b} to {overlap.end_date:%d %b}.",
        })

    available = _available(db, employee.id, leave_type, data.start_date.year)
    if days > available:
        raise field_error(422, "Not enough leave left", {
            "leave_type_id": f"Only {_fmt(available)} day(s) of {leave_type.name.lower()} left "
                             f"(this request needs {_fmt(days)}).",
        })

    request = LeaveRequest(
        employee_id=employee.id, leave_type_id=leave_type.id, start_date=data.start_date,
        end_date=data.end_date, half_day=data.half_day, days=days, reason=data.reason,
    )
    db.add(request)
    db.commit()
    return get_request_or_404(db, request.id)


def my_requests(db: Session, employee: Employee) -> list[LeaveRequest]:
    return db.scalars(
        select(LeaveRequest).options(*_LOAD)
        .where(LeaveRequest.employee_id == employee.id)
        .order_by(LeaveRequest.start_date.desc(), LeaveRequest.id.desc())
    ).all()


def cancel_request(db: Session, employee: Employee, request_id: int) -> LeaveRequest:
    request = get_request_or_404(db, request_id)
    if request.employee_id != employee.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Leave request not found")
    if request.status != LeaveStatus.PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, "Only pending requests can be cancelled. Ask HR about approved leave.")
    request.status = LeaveStatus.CANCELLED
    db.commit()
    return get_request_or_404(db, request.id)


# ------------------------------------------------------------------ admin / HR

_LOAD = (
    joinedload(LeaveRequest.employee).joinedload(Employee.department),
    joinedload(LeaveRequest.decided_by).joinedload(User.employee),
)


def get_request_or_404(db: Session, request_id: int) -> LeaveRequest:
    request = db.scalar(select(LeaveRequest).options(*_LOAD).where(LeaveRequest.id == request_id))
    if request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Leave request not found")
    return request


def list_requests(db: Session, state: LeaveStatus | None, department_id: int | None) -> dict:
    base = select(LeaveRequest).join(LeaveRequest.employee)
    if department_id:
        base = base.where(Employee.department_id == department_id)

    counts = {s.value: 0 for s in LeaveStatus}
    for value, n in db.execute(
        select(LeaveRequest.status, func.count(LeaveRequest.id)).join(LeaveRequest.employee)
        .where(*( [Employee.department_id == department_id] if department_id else []))
        .group_by(LeaveRequest.status)
    ).all():
        counts[value.value] = n

    query = base.options(*_LOAD)
    if state:
        query = query.where(LeaveRequest.status == state)
    # Pending: oldest first (first come, first decided). Others: newest dates first.
    order = (LeaveRequest.created_at, LeaveRequest.id) if state == LeaveStatus.PENDING \
        else (LeaveRequest.start_date.desc(), LeaveRequest.id.desc())
    items = db.scalars(query.order_by(*order)).unique().all()
    return {"counts": counts, "total": sum(counts.values()), "items": items}


def requests_in_range(db: Session, start: date, end: date, department_id: int | None = None) -> list[LeaveRequest]:
    """Every leave request (any status) that overlaps start..end, oldest first.
    Used by the monthly Excel export."""
    query = (
        select(LeaveRequest).join(LeaveRequest.employee).options(*_LOAD)
        .where(LeaveRequest.start_date <= end, LeaveRequest.end_date >= start)
        .order_by(LeaveRequest.start_date, LeaveRequest.id)
    )
    if department_id:
        query = query.where(Employee.department_id == department_id)
    return db.scalars(query).unique().all()


def pending_count(db: Session) -> int:
    return db.scalar(select(func.count(LeaveRequest.id)).where(LeaveRequest.status == LeaveStatus.PENDING))


def decide(db: Session, request: LeaveRequest, approve: bool, acting_user: User, note: str | None) -> LeaveRequest:
    if request.status != LeaveStatus.PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, f"This request was already {request.status.value}.")
    if acting_user.employee and acting_user.employee.id == request.employee_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can't approve or reject your own leave")
    if request.employee.user.role == UserRole.ADMIN and acting_user.role != UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only an admin can decide on an admin's leave")

    if approve:
        # Re-check: other requests may have been approved since this one was made
        available = _available(db, request.employee_id, request.leave_type, request.start_date.year,
                               exclude_id=request.id, count_pending=False)
        if request.days > available:
            raise HTTPException(status.HTTP_409_CONFLICT,
                                f"Not enough {request.leave_type.name.lower()} left ({_fmt(available)} day(s)).")

    request.status = LeaveStatus.APPROVED if approve else LeaveStatus.REJECTED
    request.decided_by_id = acting_user.id
    request.decided_at = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    request.decision_note = note
    db.commit()
    return get_request_or_404(db, request.id)


def ensure_default_types(db: Session) -> None:
    """Create the default leave types if missing (used by tests and new installs)."""
    for code, name, days in DEFAULT_LEAVE_TYPES:
        if not db.scalar(select(LeaveType.id).where(LeaveType.code == code)):
            db.add(LeaveType(code=code, name=name, days_per_year=days))
    db.commit()


def _fmt(days: Decimal) -> str:
    return f"{days:g}" if days % 1 else str(int(days))
