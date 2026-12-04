from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_staff
from app.database import get_db
from app.models import User
from app.schemas.dashboard import AdminDashboard, EmployeeDashboard
from app.services import dashboard_service
from app.services.employee_service import get_employee_or_404

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/admin", response_model=AdminDashboard)
def admin_dashboard(db: Session = Depends(get_db), _: User = Depends(require_staff)):
    """Company-wide numbers (admin/HR only)."""
    return dashboard_service.admin_dashboard(db)


@router.get("/employee", response_model=EmployeeDashboard)
def employee_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """The logged-in user's own profile. The employee is taken from the token,
    never from the request, so nobody can load someone else's dashboard."""
    if current_user.employee is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "No employee profile is linked to this account",
        )
    employee = get_employee_or_404(db, current_user.employee.id)
    return {"greeting_name": employee.first_name, "profile": employee}
