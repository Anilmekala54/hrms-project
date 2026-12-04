"""Business rules for employees.

Routes stay thin: they check who is calling, then call these functions.
Field-level problems are returned as
    {"detail": {"message": "...", "fields": {"field_name": "what is wrong"}}}
so the frontend can show each error next to the right input.
"""

import math

from fastapi import HTTPException, status
from sqlalchemy import Integer, cast, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models import Department, Designation, Employee, User
from app.models.enums import EmploymentStatus, UserRole
from app.schemas.employee import ContactUpdate, EmployeeCreate, EmployeeUpdate
from app.services.account_service import set_password

CODE_PREFIX = "EMP-"
_LOAD_RELATED = (
    joinedload(Employee.department),
    joinedload(Employee.user),
    joinedload(Employee.manager),
)


def field_error(status_code: int, message: str, fields: dict[str, str]) -> HTTPException:
    return HTTPException(status_code, detail={"message": message, "fields": fields})


# ------------------------------------------------------------------ reads


def get_employee_or_404(db: Session, employee_id: int) -> Employee:
    employee = db.scalar(
        select(Employee).options(*_LOAD_RELATED).where(Employee.id == employee_id)
    )
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")
    return employee


def list_employees(
    db: Session,
    search: str | None,
    department_id: int | None,
    employment_status: EmploymentStatus | None,
    page: int,
    page_size: int,
    designation_id: int | None = None,
) -> dict:
    conditions = []
    if search:
        full_name = func.concat(Employee.first_name, " ", Employee.last_name)
        conditions.append(or_(
            full_name.contains(search, autoescape=True),
            Employee.employee_code.contains(search, autoescape=True),
            Employee.email.contains(search, autoescape=True),
            Designation.title.contains(search, autoescape=True),
        ))
    if department_id:
        conditions.append(Employee.department_id == department_id)
    if designation_id:
        conditions.append(Employee.designation_id == designation_id)
    if employment_status:
        conditions.append(Employee.employment_status == employment_status)

    # Joined with designations so the search can match job titles too
    total = db.scalar(
        select(func.count(Employee.id))
        .join(Designation, Employee.designation_id == Designation.id)
        .where(*conditions)
    )
    items = db.scalars(
        select(Employee)
        .join(Designation, Employee.designation_id == Designation.id)
        .options(joinedload(Employee.department), joinedload(Employee.user))
        .where(*conditions)
        # Length first so EMP-9999 sorts before EMP-10000
        .order_by(func.length(Employee.employee_code), Employee.employee_code)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": math.ceil(total / page_size) if total else 0,
    }


def next_employee_code(db: Session) -> str:
    """Suggest the next ID, e.g. EMP-0111 if the highest is EMP-0110."""
    number_part = cast(func.substring(Employee.employee_code, len(CODE_PREFIX) + 1), Integer)
    highest = db.scalar(
        select(func.max(number_part)).where(Employee.employee_code.like(f"{CODE_PREFIX}%"))
    )
    return f"{CODE_PREFIX}{(highest or 0) + 1:04d}"


# ----------------------------------------------------------- rule checks


def _check_department(db: Session, department_id: int) -> None:
    department = db.get(Department, department_id)
    if department is None or not department.is_active:
        raise field_error(422, "Fix 1 field to continue", {"department_id": "Choose a department."})


def _check_designation(db: Session, designation_id: int, department_id: int, current_id: int | None = None) -> None:
    """The designation must exist, belong to the chosen department, and be active
    (an employee may keep a designation that was deactivated after they got it)."""
    designation = db.get(Designation, designation_id)
    if designation is None or designation.department_id != department_id:
        raise field_error(422, "Fix 1 field to continue",
                          {"designation_id": "Choose a designation from this department."})
    if not designation.is_active and designation_id != current_id:
        raise field_error(422, "Fix 1 field to continue",
                          {"designation_id": "This designation is no longer in use. Choose another."})


def _check_manager(db: Session, manager_id: int | None, employee_id: int | None = None) -> None:
    if manager_id is None:
        return
    error = {"manager_id": "Choose a valid reporting manager."}
    if manager_id == employee_id:
        raise field_error(422, "An employee cannot report to themselves", error)

    manager = db.get(Employee, manager_id)
    if manager is None or manager.employment_status == EmploymentStatus.INACTIVE:
        raise field_error(422, "Fix 1 field to continue", error)

    # Walk up the chain to stop loops like A -> B -> A.
    seen = set()
    current = manager
    while current is not None and current.id not in seen:
        if current.id == employee_id:
            raise field_error(422, "This would create a reporting loop", error)
        seen.add(current.id)
        current = current.manager


def _check_unique(
    db: Session,
    employee_code: str,
    email: str,
    login_email: str | None = None,
    exclude_employee_id: int | None = None,
) -> None:
    """Friendly duplicate messages. MySQL unique constraints remain the final guard."""
    errors = {}

    def taken(column, value):
        query = select(Employee.id).where(column == value)
        if exclude_employee_id:
            query = query.where(Employee.id != exclude_employee_id)
        return db.scalar(query) is not None

    if taken(Employee.employee_code, employee_code):
        errors["employee_code"] = f"Employee ID {employee_code} is already in use."
    if taken(Employee.email, email):
        errors["email"] = "Another employee already uses this work email."
    if login_email and db.scalar(select(User.id).where(User.email == login_email)):
        field = "login_email" if login_email != email else "email"
        errors.setdefault(field, "A login account with this email already exists.")

    if errors:
        count = len(errors)
        raise field_error(409, f"Fix {count} field{'s' if count > 1 else ''} to continue", errors)


def _check_permissions(acting_user: User, new_role: UserRole, target: Employee | None = None) -> None:
    """Who may grant which role, and protect against locking yourself out."""
    is_admin = acting_user.role == UserRole.ADMIN

    if new_role == UserRole.ADMIN and not is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only an admin can grant the admin role")

    if target is not None:
        if target.user.role == UserRole.ADMIN and not is_admin:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Only an admin can change an admin's record")
        if target.user_id == acting_user.id and new_role != acting_user.role:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot change your own role")


def _commit(db: Session) -> None:
    """Commit, turning a last-moment duplicate (two requests at once) into a 409."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "This employee ID or email was just taken. Please check and try again.",
        )


# ----------------------------------------------------------------- writes

_EMPLOYEE_FIELDS = (
    "first_name", "last_name", "email", "phone", "date_of_birth", "gender", "address",
    "employee_code", "department_id", "designation_id", "manager_id", "joining_date",
    "employment_status", "employment_type",
)


def create_employee(db: Session, data: EmployeeCreate, acting_user: User) -> Employee:
    login_email = data.login_email or data.email

    _check_permissions(acting_user, data.role)
    _check_unique(db, data.employee_code, data.email, login_email)
    _check_department(db, data.department_id)
    _check_designation(db, data.designation_id, data.department_id)
    _check_manager(db, data.manager_id)

    # The user and employee rows are saved in ONE transaction:
    # either both are created or neither is.
    user = User(
        email=login_email,
        role=data.role,
        is_active=data.employment_status != EmploymentStatus.INACTIVE,
    )
    # Temporary password: they must choose their own at first sign-in.
    set_password(user, data.temporary_password, temporary=True)
    employee = Employee(user=user, **{f: getattr(data, f) for f in _EMPLOYEE_FIELDS})
    db.add(employee)
    _commit(db)
    return get_employee_or_404(db, employee.id)


def update_employee(db: Session, employee: Employee, data: EmployeeUpdate, acting_user: User) -> Employee:
    _check_permissions(acting_user, data.role, target=employee)
    if employee.user_id == acting_user.id and data.employment_status == EmploymentStatus.INACTIVE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot deactivate your own account")
    _check_unique(db, data.employee_code, data.email, exclude_employee_id=employee.id)
    _check_department(db, data.department_id)
    _check_designation(db, data.designation_id, data.department_id, current_id=employee.designation_id)
    _check_manager(db, data.manager_id, employee_id=employee.id)

    for field in _EMPLOYEE_FIELDS:
        setattr(employee, field, getattr(data, field))
    employee.user.role = data.role
    employee.user.is_active = data.employment_status != EmploymentStatus.INACTIVE
    _commit(db)
    return get_employee_or_404(db, employee.id)


def set_employment_status(
    db: Session, employee: Employee, new_status: EmploymentStatus, acting_user: User
) -> Employee:
    """Deactivate (status 'inactive') or reactivate. Login access follows the status."""
    _check_permissions(acting_user, employee.user.role, target=employee)
    if employee.user_id == acting_user.id and new_status == EmploymentStatus.INACTIVE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot deactivate your own account")

    employee.employment_status = new_status
    employee.user.is_active = new_status != EmploymentStatus.INACTIVE
    _commit(db)
    return get_employee_or_404(db, employee.id)


def reset_password(db: Session, employee: Employee, temporary_password: str, acting_user: User) -> Employee:
    """Admin/HR sets a new temporary password. Signs the employee out everywhere;
    they must choose their own password at next sign-in."""
    _check_permissions(acting_user, employee.user.role, target=employee)
    if employee.user_id == acting_user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Use Change password to update your own password")

    set_password(employee.user, temporary_password, temporary=True)
    _commit(db)
    return get_employee_or_404(db, employee.id)


def update_own_contact(db: Session, employee: Employee, data: ContactUpdate) -> Employee:
    """Employees may change only their phone number and address."""
    employee.phone = data.phone
    employee.address = data.address
    _commit(db)
    return get_employee_or_404(db, employee.id)
