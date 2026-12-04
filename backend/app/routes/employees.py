from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import STAFF_ROLES, get_current_user, require_staff
from app.database import get_db
from app.models import User
from app.models.enums import EmploymentStatus
from app.schemas.common import Page
from app.schemas.employee import (
    EmployeeCreate,
    EmployeeDetail,
    EmployeeListItem,
    EmployeeStatusUpdate,
    EmployeeUpdate,
    NextEmployeeCode,
    PasswordResetRequest,
)
from app.services import employee_service as service

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.post("", response_model=EmployeeDetail, status_code=status.HTTP_201_CREATED)
def create_employee(
    data: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    """Create an employee and their login account together (admin/HR only)."""
    return service.create_employee(db, data, current_user)


@router.get("", response_model=Page[EmployeeListItem])
def list_employees(
    q: str | None = Query(default=None, max_length=100, description="Search name, ID, email or designation"),
    department_id: int | None = Query(default=None, gt=0),
    designation_id: int | None = Query(default=None, gt=0),
    status: EmploymentStatus | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    search = q.strip() if q else None
    return service.list_employees(db, search, department_id, status, page, page_size, designation_id)


# Declared before "/{employee_id}" so "next-code" is not read as an id.
@router.get("/next-code", response_model=NextEmployeeCode)
def suggest_next_code(db: Session = Depends(get_db), _: User = Depends(require_staff)):
    return {"employee_code": service.next_employee_code(db)}


@router.get("/{employee_id}", response_model=EmployeeDetail)
def get_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Admin/HR can view anyone. An employee can view only their own record."""
    if current_user.role not in STAFF_ROLES:
        own = current_user.employee
        if own is None or own.id != employee_id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only view your own profile")
    return service.get_employee_or_404(db, employee_id)


@router.put("/{employee_id}", response_model=EmployeeDetail)
def update_employee(
    employee_id: int,
    data: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    employee = service.get_employee_or_404(db, employee_id)
    return service.update_employee(db, employee, data, current_user)


@router.patch("/{employee_id}/status", response_model=EmployeeDetail)
def change_status(
    employee_id: int,
    data: EmployeeStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    """Set status to 'inactive' to deactivate (also blocks login), or back to reactivate."""
    employee = service.get_employee_or_404(db, employee_id)
    return service.set_employment_status(db, employee, data.employment_status, current_user)


@router.post("/{employee_id}/reset-password", response_model=EmployeeDetail)
def reset_password(
    employee_id: int,
    data: PasswordResetRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    """Set a new temporary password (admin/HR). The employee is signed out and
    must choose their own password at next sign-in."""
    employee = service.get_employee_or_404(db, employee_id)
    return service.reset_password(db, employee, data.temporary_password, current_user)
