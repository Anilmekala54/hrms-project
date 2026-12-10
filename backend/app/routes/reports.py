from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_staff
from app.database import get_db
from app.models import Department, User
from app.schemas.report import AttendanceReport, EmployeeReport
from app.services import report_service as service

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/attendance", response_model=AttendanceReport)
def attendance(
    start: date | None = Query(default=None, description="YYYY-MM-DD. Leave both dates empty for this month"),
    end: date | None = Query(default=None, description="YYYY-MM-DD, at most 92 days after start"),
    department_id: int | None = Query(default=None, gt=0, description="Optional: only this department"),
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    """Attendance report (Admin/HR only): attendance rate, late arrivals, absences and
    missing check-outs for a date range, in total and per department."""
    _check_department(db, department_id)
    first, last = service.parse_range(start, end)
    return service.attendance_report(db, first, last, department_id)


@router.get("/employees", response_model=EmployeeReport)
def employees(
    start: date | None = Query(default=None, description="YYYY-MM-DD. Leave both dates empty for this month"),
    end: date | None = Query(default=None, description="YYYY-MM-DD, at most 92 days after start"),
    department_id: int | None = Query(default=None, gt=0, description="Optional: only this department"),
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    """Employee report (Admin/HR only): headcount, new joiners, probation / notice,
    employment types and a per-department breakdown. Read-only.
    Status is the current status; "deactivated" is the current count."""
    _check_department(db, department_id)
    first, last = service.parse_range(start, end)
    return service.employee_report(db, first, last, department_id)


def _check_department(db: Session, department_id: int | None) -> None:
    if department_id and db.get(Department, department_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Department not found")
