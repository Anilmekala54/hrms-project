"""Import every model here so Base.metadata knows about all tables.

Alembic's env.py imports this package; any new model file must be
added below or autogenerate will not see it.
"""

from app.models.account_token import AccountToken, RateLimitHit, TokenPurpose
from app.models.attendance import Attendance, AttendanceBreak
from app.models.company_settings import CompanySettings
from app.models.department import Department
from app.models.designation import Designation
from app.models.employee import Employee
from app.models.holiday import Holiday, HolidayType
from app.models.leave import LeaveRequest, LeaveStatus, LeaveType
from app.models.user import User

__all__ = ["AccountToken", "RateLimitHit", "TokenPurpose", "Attendance", "AttendanceBreak", "CompanySettings", "Department", "Designation", "Employee", "Holiday", "HolidayType", "LeaveRequest", "LeaveStatus", "LeaveType", "User"]
