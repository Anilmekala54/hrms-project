"""Attendance responses. Times are returned in the company time zone
(with their UTC offset, e.g. 2026-12-04T09:02:00+05:30)."""

from datetime import date, datetime

from pydantic import BaseModel


class AttendanceRules(BaseModel):
    timezone: str
    work_day_start: str
    work_day_end: str
    late_grace_minutes: int
    min_work_hours: float
    weekly_off_days: list[str]


class BreakPeriod(BaseModel):
    start_at: datetime
    end_at: datetime | None


class TodayAttendance(BaseModel):
    """The signed-in employee's day, for the check-in card."""

    date: date
    server_time: datetime
    # not_checked_in | working | on_break | checked_out | absent | on_leave | holiday | weekly_off
    status: str
    is_working_day: bool
    holiday: str | None = None   # public holiday name, if today is one
    check_in_at: datetime | None
    check_out_at: datetime | None
    worked_seconds: int        # breaks excluded; live while working
    break_seconds: int
    on_break_since: datetime | None
    is_late: bool
    is_early_departure: bool
    leave: str | None = None   # "full" / "half" when on approved leave today
    breaks: list[BreakPeriod]
    rules: AttendanceRules


class DayRow(BaseModel):
    date: date
    # present | late | early_departure | missing_checkout | absent | working | on_break | not_checked_in | on_leave | holiday | weekly_off
    status: str
    check_in_at: datetime | None
    check_out_at: datetime | None
    worked_minutes: int | None
    break_minutes: int
    is_late: bool
    is_early_departure: bool
    leave: str | None = None   # approved leave that day: "full" / "half"
    holiday: str | None = None  # public holiday name


class AttendanceSummary(BaseModel):
    present: int
    late: int
    absent: int
    missing_checkout: int
    early_departure: int
    leave: float = 0           # leave days (half days count 0.5)
    avg_worked_minutes: int | None


class MyAttendanceHistory(BaseModel):
    start: date
    end: date
    timezone: str
    summary: AttendanceSummary
    days: list[DayRow]


class PersonInfo(BaseModel):
    employee_id: int
    employee_code: str
    full_name: str
    department: str
    designation: str


class EmployeeAttendanceInfo(PersonInfo):
    """Who the month belongs to (for the Admin/HR view)."""
    employment_status: str      # e.g. "active" or "inactive" (deactivated people stay visible)
    joining_date: date


class EmployeeMonthAttendance(MyAttendanceHistory):
    """One employee's month for Admin/HR: the same days and summary the employee
    sees in "My Attendance", plus who they are."""
    month: str                  # "YYYY-MM"
    employee: EmployeeAttendanceInfo


class DailyRow(PersonInfo, DayRow):
    pass


class DailyReport(BaseModel):
    date: date
    today: date            # office "today", so the page knows not to go further
    is_working_day: bool
    holiday: str | None = None
    timezone: str
    counts: dict[str, int]
    total: int
    rows: list[DailyRow]


class MonthlyRow(PersonInfo, AttendanceSummary):
    pass


class MonthlyReport(BaseModel):
    start: date
    end: date
    current_month: str     # YYYY-MM in office time
    working_days_so_far: int
    rows: list[MonthlyRow]


class TodayCounts(BaseModel):
    date: date
    is_working_day: bool
    holiday: str | None = None
    total: int
    checked_in: int
    late: int
    on_break: int
    not_checked_in: int
    absent: int
    on_leave: int = 0
