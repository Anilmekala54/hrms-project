from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_staff
from app.database import get_db
from app.models import Employee, User
from app.schemas.attendance import DailyReport, MonthlyReport, MyAttendanceHistory, TodayAttendance
from app.services import attendance_service as service

router = APIRouter(prefix="/attendance", tags=["Attendance"])


def current_employee(user: User = Depends(get_current_user)) -> Employee:
    """The employee record of the signed-in user. Taken from the token, so nobody
    can check in or read attendance for someone else."""
    if user.employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No employee profile is linked to this account")
    return user.employee


# ------------------------------------------------------------------ my attendance

@router.get("/me/today", response_model=TodayAttendance)
def my_today(db: Session = Depends(get_db), employee: Employee = Depends(current_employee)):
    return service.today_view(db, employee)


@router.post("/me/check-in", response_model=TodayAttendance)
def check_in(db: Session = Depends(get_db), employee: Employee = Depends(current_employee)):
    """Start the day. The time is taken from the server clock."""
    return service.check_in(db, employee)


@router.post("/me/break/start", response_model=TodayAttendance)
def start_break(db: Session = Depends(get_db), employee: Employee = Depends(current_employee)):
    return service.start_break(db, employee)


@router.post("/me/break/end", response_model=TodayAttendance)
def end_break(db: Session = Depends(get_db), employee: Employee = Depends(current_employee)):
    return service.end_break(db, employee)


@router.post("/me/check-out", response_model=TodayAttendance)
def check_out(db: Session = Depends(get_db), employee: Employee = Depends(current_employee)):
    """End the day (also ends a break in progress)."""
    return service.check_out(db, employee)


@router.get("/me/history", response_model=MyAttendanceHistory)
def my_history(
    month: str | None = Query(default=None, description="YYYY-MM; default this month"),
    start: date | None = Query(default=None, description="Use with end instead of month"),
    end: date | None = None,
    db: Session = Depends(get_db),
    employee: Employee = Depends(current_employee),
):
    """Your days, newest first. Either a month, or a start/end range (max 62 days)."""
    if start and end:
        return service.my_history(db, employee, start, end)
    first, last = service.parse_month(month)
    return service.my_history(db, employee, first, last)


# ------------------------------------------------------------------ admin / HR reports

@router.get("/daily", response_model=DailyReport)
def daily(
    day: date | None = Query(default=None, alias="date", description="YYYY-MM-DD; default today"),
    department_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    """Everyone's attendance for one day, exceptions first."""
    return service.daily_report(db, day or service.local_today(), department_id)


@router.get("/monthly", response_model=MonthlyReport)
def monthly(
    month: str | None = Query(default=None, description="YYYY-MM; default this month"),
    department_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    first, last = service.parse_month(month)
    return service.monthly_report(db, first, last, department_id)

