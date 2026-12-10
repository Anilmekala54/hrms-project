from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_staff
from app.database import get_db
from app.models import Employee, LeaveStatus, LeaveType, User
from app.routes.attendance import current_employee
from app.schemas.leave import (
    BalancesOut,
    DecisionIn,
    LeavePreview,
    LeaveRequestCreate,
    LeaveRequestList,
    LeaveRequestOut,
    LeaveTypeOut,
    PendingCount,
)
from app.services import leave_service as service
from app.services.employee_service import get_employee_or_404

router = APIRouter(prefix="/leave", tags=["Leave"])


@router.get("/types", response_model=list[LeaveTypeOut])
def leave_types(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.scalars(select(LeaveType).where(LeaveType.is_active.is_(True)).order_by(LeaveType.id)).all()


# ------------------------------------------------------------------ my leave

@router.get("/me/balances", response_model=BalancesOut)
def my_balances(
    year: int | None = Query(default=None, ge=2000, le=2100),
    db: Session = Depends(get_db),
    employee: Employee = Depends(current_employee),
):
    return service.balances(db, employee, year)


@router.get("/me/preview", response_model=LeavePreview)
def preview(
    leave_type_id: int = Query(gt=0),
    start_date: date = Query(),
    end_date: date = Query(),
    half_day: bool = False,
    db: Session = Depends(get_db),
    employee: Employee = Depends(current_employee),
):
    """Days this request would use and what would be left (for the Apply for Leave side card)."""
    return service.preview(db, employee, leave_type_id, start_date, end_date, half_day)


@router.get("/me/requests", response_model=list[LeaveRequestOut])
def my_requests(db: Session = Depends(get_db), employee: Employee = Depends(current_employee)):
    return [LeaveRequestOut.build(r) for r in service.my_requests(db, employee)]


@router.post("/me/requests", response_model=LeaveRequestOut, status_code=status.HTTP_201_CREATED)
def apply(data: LeaveRequestCreate, db: Session = Depends(get_db), employee: Employee = Depends(current_employee)):
    return LeaveRequestOut.build(service.create_request(db, employee, data))


@router.post("/me/requests/{request_id}/cancel", response_model=LeaveRequestOut)
def cancel(request_id: int, db: Session = Depends(get_db), employee: Employee = Depends(current_employee)):
    """Withdraw your own request while it is still pending."""
    return LeaveRequestOut.build(service.cancel_request(db, employee, request_id))


# ------------------------------------------------------------------ admin / HR

@router.get("/requests", response_model=LeaveRequestList)
def all_requests(
    state: LeaveStatus | None = Query(default=None, alias="status"),
    department_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    result = service.list_requests(db, state, department_id)
    return {**result, "items": [LeaveRequestOut.build(r) for r in result["items"]]}


@router.get("/employees/{employee_id}/balances", response_model=BalancesOut)
def employee_balances(
    employee_id: int,
    year: int | None = Query(default=None, ge=2000, le=2100, description="Default: this year"),
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    """One employee's leave balances for a year (Admin/HR only).
    The same numbers the employee sees on their own leave page."""
    employee = get_employee_or_404(db, employee_id)
    return service.balances(db, employee, year)


@router.get("/employees/{employee_id}/requests", response_model=list[LeaveRequestOut])
def employee_requests(employee_id: int, db: Session = Depends(get_db), _: User = Depends(require_staff)):
    """Every leave request of one employee, newest first, any status (Admin/HR only)."""
    employee = get_employee_or_404(db, employee_id)
    return [LeaveRequestOut.build(r) for r in service.my_requests(db, employee)]


@router.get("/pending-count", response_model=PendingCount)
def pending(db: Session = Depends(get_db), _: User = Depends(require_staff)):
    """For the badge on "Leave Management" in the sidebar."""
    return {"pending": service.pending_count(db)}


@router.post("/requests/{request_id}/approve", response_model=LeaveRequestOut)
def approve(
    request_id: int,
    data: DecisionIn | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_staff),
):
    request = service.get_request_or_404(db, request_id)
    return LeaveRequestOut.build(service.decide(db, request, True, user, data.note if data else None))


@router.post("/requests/{request_id}/reject", response_model=LeaveRequestOut)
def reject(
    request_id: int,
    data: DecisionIn | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_staff),
):
    request = service.get_request_or_404(db, request_id)
    return LeaveRequestOut.build(service.decide(db, request, False, user, data.note if data else None))
