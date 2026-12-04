from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user, require_staff
from app.database import get_db
from app.models import Department, Designation, Employee, User
from app.models.enums import EmploymentStatus
from app.schemas.designation import DesignationCreate, DesignationResponse, DesignationUpdate
from app.services.employee_service import field_error

router = APIRouter(prefix="/designations", tags=["Designations"])


def _active_employee_count():
    """Employees (not inactive) holding each designation, as a correlated subquery."""
    return (
        select(func.count(Employee.id))
        .where(
            Employee.designation_id == Designation.id,
            Employee.employment_status != EmploymentStatus.INACTIVE,
        )
        .correlate(Designation)
        .scalar_subquery()
    )


def _response(db: Session, designation: Designation) -> DesignationResponse:
    count = db.scalar(
        select(func.count(Employee.id)).where(
            Employee.designation_id == designation.id,
            Employee.employment_status != EmploymentStatus.INACTIVE,
        )
    )
    response = DesignationResponse.model_validate(designation)
    response.employee_count = count
    return response


def _check(db: Session, data: DesignationCreate, exclude_id: int | None = None) -> None:
    department = db.get(Department, data.department_id)
    if department is None or not department.is_active:
        raise field_error(422, "Fix 1 field to continue", {"department_id": "Choose a department."})

    query = select(Designation.id).where(
        Designation.department_id == data.department_id, Designation.title == data.title
    )
    if exclude_id:
        query = query.where(Designation.id != exclude_id)
    if db.scalar(query):
        raise field_error(409, "Fix 1 field to continue",
                          {"title": f"{data.title} already exists in {department.name}."})


@router.get("", response_model=list[DesignationResponse])
def list_designations(
    department_id: int | None = Query(default=None, gt=0),
    include_inactive: bool = True,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Designations with how many current employees hold each.
    Filter by department for the employee form's dropdown."""
    query = (
        select(Designation, _active_employee_count())
        .join(Designation.department)
        .options(joinedload(Designation.department))
        .order_by(Department.name, Designation.title)
    )
    if department_id:
        query = query.where(Designation.department_id == department_id)
    if not include_inactive:
        query = query.where(Designation.is_active.is_(True))

    results = []
    for designation, count in db.execute(query).all():
        response = DesignationResponse.model_validate(designation)
        response.employee_count = count
        results.append(response)
    return results


@router.post("", response_model=DesignationResponse, status_code=status.HTTP_201_CREATED)
def create_designation(
    data: DesignationCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    _check(db, data)
    designation = Designation(title=data.title, department_id=data.department_id, level=data.level)
    db.add(designation)
    db.commit()
    db.refresh(designation)
    return _response(db, designation)


@router.put("/{designation_id}", response_model=DesignationResponse)
def update_designation(
    designation_id: int,
    data: DesignationUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    """Rename, change level, move department or deactivate.
    Moving to another department is only allowed while nobody holds it,
    because an employee's designation must match their department."""
    designation = db.get(Designation, designation_id)
    if designation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Designation not found")

    _check(db, data, exclude_id=designation.id)
    if data.department_id != designation.department_id:
        holders = db.scalar(select(func.count(Employee.id)).where(Employee.designation_id == designation.id))
        if holders:
            raise field_error(409, "Fix 1 field to continue", {
                "department_id": f"{holders} employee(s) hold this designation. "
                                 "Move them first, or create a new designation in the other department.",
            })

    designation.title = data.title
    designation.department_id = data.department_id
    designation.level = data.level
    designation.is_active = data.is_active
    db.commit()
    db.refresh(designation)
    return _response(db, designation)
