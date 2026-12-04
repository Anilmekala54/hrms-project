from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import EmploymentStatus
from app.schemas.attendance import TodayCounts
from app.schemas.employee import EmployeeDetail
from app.schemas.leave import LeaveRequestOut


class StatusCounts(BaseModel):
    probation: int = 0
    active: int = 0
    notice: int = 0
    inactive: int = 0


class AdminStats(BaseModel):
    total_employees: int        # every employee record
    active_employees: int       # everyone who is not inactive (active + probation + notice)
    inactive_employees: int     # deactivated
    department_count: int       # active departments
    joined_this_month: int      # joining_date in the current calendar month
    by_status: StatusCounts


class DepartmentHeadcount(BaseModel):
    id: int
    name: str
    employee_count: int  # active employees only


class RecentEmployee(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_code: str
    full_name: str
    designation: str
    department_name: str
    joining_date: date
    employment_status: EmploymentStatus
    created_at: datetime


class AdminDashboard(BaseModel):
    stats: AdminStats
    attendance_today: TodayCounts
    pending_leave_count: int
    pending_leave: list[LeaveRequestOut]   # oldest first, up to 4
    departments: list[DepartmentHeadcount]
    recent_employees: list[RecentEmployee]


class EmployeeDashboard(BaseModel):
    """Everything the employee's home page needs, for the logged-in user only."""

    greeting_name: str
    profile: EmployeeDetail
