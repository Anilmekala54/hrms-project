"""Numbers for the dashboards, calculated live from MySQL on every request."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Department, Employee
from app.models.enums import EmploymentStatus
from app.models.leave import LeaveStatus
from app.schemas.leave import LeaveRequestOut
from app.services import attendance_service, leave_service

RECENT_EMPLOYEES_LIMIT = 5


def _first_day_of_next_month(today: date) -> date:
    if today.month == 12:
        return date(today.year + 1, 1, 1)
    return date(today.year, today.month + 1, 1)


def admin_dashboard(db: Session) -> dict:
    # Employees per status in one query: {"active": 12, "probation": 3, ...}
    status_rows = db.execute(
        select(Employee.employment_status, func.count(Employee.id))
        .group_by(Employee.employment_status)
    ).all()
    by_status = {status.value: count for status, count in status_rows}

    total = sum(by_status.values())
    inactive = by_status.get(EmploymentStatus.INACTIVE.value, 0)

    today = date.today()
    joined_this_month = db.scalar(
        select(func.count(Employee.id)).where(
            Employee.joining_date >= today.replace(day=1),
            Employee.joining_date < _first_day_of_next_month(today),
        )
    )

    department_count = db.scalar(
        select(func.count(Department.id)).where(Department.is_active.is_(True))
    )

    # Active headcount per department, biggest first (for the bar chart).
    # Outer join keeps departments that have no employees yet.
    active_employee = (Employee.department_id == Department.id) & (
        Employee.employment_status != EmploymentStatus.INACTIVE
    )
    department_rows = db.execute(
        select(Department.id, Department.name, func.count(Employee.id).label("employee_count"))
        .outerjoin(Employee, active_employee)
        .where(Department.is_active.is_(True))
        .group_by(Department.id, Department.name)
        .order_by(func.count(Employee.id).desc(), Department.name)
    ).all()

    recent = db.scalars(
        select(Employee)
        .options(joinedload(Employee.department))
        .order_by(Employee.created_at.desc(), Employee.id.desc())
        .limit(RECENT_EMPLOYEES_LIMIT)
    ).all()

    return {
        "stats": {
            "total_employees": total,
            "active_employees": total - inactive,
            "inactive_employees": inactive,
            "department_count": department_count,
            "joined_this_month": joined_this_month,
            "by_status": by_status,
        },
        "attendance_today": attendance_service.today_counts(db),
        "pending_leave_count": leave_service.pending_count(db),
        "pending_leave": [LeaveRequestOut.build(r) for r in
                          leave_service.list_requests(db, LeaveStatus.PENDING, None)["items"][:4]],
        "departments": [row._asdict() for row in department_rows],
        "recent_employees": [
            {
                "id": e.id,
                "employee_code": e.employee_code,
                "full_name": e.full_name,
                "designation": e.designation,
                "department_name": e.department.name,
                "joining_date": e.joining_date,
                "employment_status": e.employment_status,
                "created_at": e.created_at,
            }
            for e in recent
        ],
    }
