from datetime import date

from pydantic import BaseModel


class AttendanceTotals(BaseModel):
    employees: int
    attendance_rate: float | None   # percent, e.g. 91.2; None when nobody was expected in yet
    present: int
    absent: int
    late: int
    early_departure: int
    missing_checkout: int
    leave: float                    # approved leave days (half days count 0.5)


class DepartmentAttendance(AttendanceTotals):
    department_id: int
    department: str


class AttendanceReport(BaseModel):
    start: date
    end: date
    working_days: int               # working days in the range up to today
    summary: AttendanceTotals
    departments: list[DepartmentAttendance]


# ------------------------------------------------------------------ employee report

class PeopleTotals(BaseModel):
    headcount: int      # joined by the end date and not deactivated
    joined: int         # joining date inside the range
    probation: int      # current status, among the headcount
    notice: int
    deactivated: int    # deactivated now (the exit date is not stored yet)


class DepartmentPeople(PeopleTotals):
    department_id: int
    department: str


class TypeCount(BaseModel):
    employment_type: str   # full_time | part_time | contract | intern
    headcount: int


class Joiner(BaseModel):
    employee_id: int
    employee_code: str
    full_name: str
    department: str
    designation: str
    joining_date: date
    employment_status: str
    employment_type: str


class EmployeeReport(BaseModel):
    start: date
    end: date
    summary: PeopleTotals
    by_type: list[TypeCount]
    departments: list[DepartmentPeople]
    joiners: list[Joiner]           # oldest joining date first
