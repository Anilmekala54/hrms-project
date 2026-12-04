from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_staff
from app.database import get_db
from app.models import Department, Employee, User
from app.models.enums import EmploymentStatus
from app.schemas.department import DepartmentCreate, DepartmentResponse
from app.services.employee_service import field_error

router = APIRouter(prefix="/departments", tags=["Departments"])


def _with_count(department: Department, count: int) -> DepartmentResponse:
    response = DepartmentResponse.model_validate(department)
    response.employee_count = count
    return response


@router.get("", response_model=list[DepartmentResponse])
def list_departments(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """All departments with how many current (not inactive) employees each has."""
    active_count = (
        select(func.count(Employee.id))
        .where(
            Employee.department_id == Department.id,
            Employee.employment_status != EmploymentStatus.INACTIVE,
        )
        .correlate(Department)
        .scalar_subquery()
    )
    rows = db.execute(select(Department, active_count).order_by(Department.name)).all()
    return [_with_count(department, count) for department, count in rows]


@router.post("", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    data: DepartmentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    errors = {}
    if db.scalar(select(Department.id).where(Department.name == data.name)):
        errors["name"] = f"A department named {data.name} already exists."
    if data.code and db.scalar(select(Department.id).where(Department.code == data.code)):
        errors["code"] = f"Department code {data.code} is already in use."
    if errors:
        raise field_error(409, "Fix the highlighted fields", errors)

    department = Department(name=data.name, code=data.code, description=data.description)
    db.add(department)
    db.commit()
    db.refresh(department)
    return _with_count(department, 0)
