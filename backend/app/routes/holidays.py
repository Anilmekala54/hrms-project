from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_staff
from app.database import get_db
from app.models import Holiday, LeaveRequest, LeaveStatus, User
from app.schemas.holiday import HolidayIn, HolidayList, HolidayOut
from app.services.attendance_service import local_today, public_holidays
from app.services.employee_service import field_error
from app.services.leave_service import count_days

router = APIRouter(prefix="/holidays", tags=["Holidays"])


@router.get("", response_model=HolidayList)
def list_holidays(
    start: date | None = Query(default=None, description="Default: 1 Jan this year"),
    end: date | None = Query(default=None, description="Default: 31 Dec next year"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Holidays in a date range (everyone can see the calendar)."""
    today = local_today()
    start = start or date(today.year, 1, 1)
    end = end or date(today.year + 1, 12, 31)
    items = db.scalars(select(Holiday).where(Holiday.date >= start, Holiday.date <= end).order_by(Holiday.date)).all()
    return {"start": start, "end": end, "today": today, "items": items}


def _save(db: Session, holiday: Holiday, affected: set[date]) -> None:
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise field_error(409, "Fix 1 field to continue", {"date": "There is already a holiday on this date."}) from None
    _recount_leave(db, affected)
    db.commit()


def _recount_leave(db: Session, days: set[date]) -> None:
    """Holidays changed on these dates: recalculate pending/approved leave that covers them,
    so nobody is charged leave for a day the office is closed (or vice versa)."""
    for day in days:
        requests = db.scalars(select(LeaveRequest).where(
            LeaveRequest.status.in_((LeaveStatus.PENDING, LeaveStatus.APPROVED)),
            LeaveRequest.start_date <= day,
            LeaveRequest.end_date >= day,
        )).all()
        for r in requests:
            holidays = set(public_holidays(db, r.start_date, r.end_date))
            r.days = count_days(r.start_date, r.end_date, r.half_day, holidays)


@router.post("", response_model=HolidayOut, status_code=status.HTTP_201_CREATED)
def add_holiday(data: HolidayIn, db: Session = Depends(get_db), _: User = Depends(require_staff)):
    holiday = Holiday(date=data.date, name=data.name, type=data.type)
    db.add(holiday)
    _save(db, holiday, {data.date})
    db.refresh(holiday)
    return holiday


@router.put("/{holiday_id}", response_model=HolidayOut)
def update_holiday(holiday_id: int, data: HolidayIn, db: Session = Depends(get_db), _: User = Depends(require_staff)):
    holiday = db.get(Holiday, holiday_id)
    if holiday is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Holiday not found")
    affected = {holiday.date, data.date}
    holiday.date, holiday.name, holiday.type = data.date, data.name, data.type
    _save(db, holiday, affected)
    db.refresh(holiday)
    return holiday


@router.delete("/{holiday_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_holiday(holiday_id: int, db: Session = Depends(get_db), _: User = Depends(require_staff)):
    holiday = db.get(Holiday, holiday_id)
    if holiday is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Holiday not found")
    day = holiday.date
    db.delete(holiday)
    db.flush()
    _recount_leave(db, {day})
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
