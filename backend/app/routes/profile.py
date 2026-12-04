from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.schemas.employee import ContactUpdate, EmployeeDetail
from app.services import employee_service as service

router = APIRouter(prefix="/profile", tags=["My profile"])


@router.patch("/contact", response_model=EmployeeDetail)
def update_my_contact(
    data: ContactUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update your own phone number and address. Which employee is updated comes
    from the token, never from the request."""
    if current_user.employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No employee profile is linked to this account")
    employee = service.get_employee_or_404(db, current_user.employee.id)
    return service.update_own_contact(db, employee, data)
