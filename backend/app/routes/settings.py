from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles, require_staff
from app.database import get_db
from app.models import User
from app.models.enums import UserRole
from app.schemas.settings import WorkingHoursOut, WorkingHoursUpdate
from app.services import settings_service as service

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("/working-hours", response_model=WorkingHoursOut)
def working_hours(db: Session = Depends(get_db), _: User = Depends(require_staff)):
    """Working hours and attendance policy (Admin and HR can view)."""
    return service.get_working_hours(db)


@router.put("/working-hours", response_model=WorkingHoursOut)
def update_working_hours(
    data: WorkingHoursUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Change working hours and attendance policy (Admin only).
    Late marks already saved don't change; early departures and weekly off days are
    recalculated, so past days in reports can change."""
    return service.update_working_hours(db, data, user)
