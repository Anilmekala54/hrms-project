"""Request and response shapes for the employee APIs.

Input rules live here so every endpoint validates the same way. Rules that
need the database (unique IDs, department exists, ...) live in
app/services/employee_service.py.
"""

import re
from datetime import date, datetime, timedelta

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    ValidationInfo,
    field_validator,
)

from app.models.enums import EmploymentStatus, EmploymentType, Gender, UserRole
from app.schemas.common import check_password_rules, check_phone, strip_text

EMPLOYEE_CODE_PATTERN = re.compile(r"^EMP-\d{4,6}$")
NAME_EXTRA_CHARS = set(" .'-")
MIN_AGE = 14
MAX_AGE = 100
EARLIEST_JOINING_DATE = date(1950, 1, 1)


def _shift_years(day: date, years: int) -> date:
    """Same calendar day `years` later (negative = earlier); 29 Feb becomes 28 Feb."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, day=28)


def _years_ago(years: int, today: date) -> date:
    return _shift_years(today, -years)


def _years_after(day: date, years: int) -> date:
    return _shift_years(day, years)


# ---------------------------------------------------------------- requests


class EmployeeBase(BaseModel):
    """Fields shared by create (POST) and full update (PUT)."""

    # Personal information
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr  # work email
    phone: str | None = Field(default=None, max_length=20)
    date_of_birth: date | None = None
    gender: Gender | None = None
    address: str | None = Field(default=None, max_length=500)

    # Employment information
    employee_code: str = Field(description="Format EMP-0000")
    department_id: int = Field(gt=0)
    designation_id: int = Field(gt=0)  # from the designations list, same department
    manager_id: int | None = Field(default=None, gt=0)
    joining_date: date
    employment_status: EmploymentStatus = EmploymentStatus.PROBATION
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    role: UserRole = UserRole.EMPLOYEE

    @field_validator(
        "first_name", "last_name", "email", "phone", "address",
        "employee_code", mode="before",
    )
    @classmethod
    def trim(cls, value):
        return strip_text(value)

    @field_validator("first_name", "last_name")
    @classmethod
    def check_name(cls, value: str) -> str:
        if not all(ch.isalpha() or ch in NAME_EXTRA_CHARS for ch in value):
            raise ValueError("Use letters, spaces, apostrophes, dots or hyphens only")
        return value

    @field_validator("email")
    @classmethod
    def lower_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        return check_phone(value)

    @field_validator("employee_code")
    @classmethod
    def check_employee_code(cls, value: str) -> str:
        value = value.upper()
        if not EMPLOYEE_CODE_PATTERN.match(value):
            raise ValueError("Use the format EMP-0000")
        return value

    @field_validator("date_of_birth")
    @classmethod
    def check_date_of_birth(cls, value: date | None) -> date | None:
        if value is None:
            return None
        today = date.today()
        if value > _years_ago(MIN_AGE, today):
            raise ValueError(f"Employee must be at least {MIN_AGE} years old")
        if value < _years_ago(MAX_AGE, today):
            raise ValueError("Enter a valid date of birth")
        return value

    @field_validator("joining_date")
    @classmethod
    def check_joining_date(cls, value: date, info: ValidationInfo) -> date:
        today = date.today()
        if value < EARLIEST_JOINING_DATE:
            raise ValueError("Enter a valid joining date")
        if value > today + timedelta(days=365):
            raise ValueError("Joining date cannot be more than a year in the future")
        dob = info.data.get("date_of_birth")
        if dob and value < _years_after(dob, MIN_AGE):
            raise ValueError(f"Joining date must be after the employee turned {MIN_AGE}")
        return value


class EmployeeCreate(EmployeeBase):
    # Account information. login_email defaults to the work email.
    login_email: EmailStr | None = None
    temporary_password: str = Field(max_length=72)

    @field_validator("login_email", mode="before")
    @classmethod
    def trim_login_email(cls, value):
        return strip_text(value)

    @field_validator("login_email")
    @classmethod
    def lower_login_email(cls, value: str | None) -> str | None:
        return value.lower() if value else None

    @field_validator("temporary_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return check_password_rules(value)


class EmployeeUpdate(EmployeeBase):
    """PUT replaces every editable field. Login email and password are not changed here."""


class EmployeeStatusUpdate(BaseModel):
    employment_status: EmploymentStatus


class PasswordResetRequest(BaseModel):
    """Admin/HR sets a new temporary password for an employee."""

    temporary_password: str = Field(max_length=72)

    @field_validator("temporary_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return check_password_rules(value)


class ContactUpdate(BaseModel):
    """The fields an employee may change on their own profile."""

    phone: str | None = Field(default=None, max_length=20)
    address: str | None = Field(default=None, max_length=500)

    @field_validator("phone", "address", mode="before")
    @classmethod
    def trim(cls, value):
        return strip_text(value)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        return check_phone(value)


# --------------------------------------------------------------- responses


class DepartmentBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class PersonBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_code: str
    full_name: str


class AccountInfo(BaseModel):
    """The linked login account. Never includes the password hash."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: UserRole
    is_active: bool
    must_change_password: bool  # still using a temporary password
    last_login_at: datetime | None


class EmployeeListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_code: str
    first_name: str
    last_name: str
    full_name: str
    email: str
    phone: str | None
    designation: str             # job title text
    designation_id: int
    designation_level: str | None
    department: DepartmentBrief
    joining_date: date
    employment_status: EmploymentStatus
    employment_type: EmploymentType
    account: AccountInfo = Field(validation_alias="user")


class EmployeeDetail(EmployeeListItem):
    date_of_birth: date | None
    gender: Gender | None
    address: str | None
    manager: PersonBrief | None
    created_at: datetime
    updated_at: datetime


class NextEmployeeCode(BaseModel):
    employee_code: str
