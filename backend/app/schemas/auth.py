from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import EmploymentStatus, UserRole
from app.schemas.common import check_password_rules


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class EmployeeSummary(BaseModel):
    """The small slice of the employee record that /me returns."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_code: str
    first_name: str
    last_name: str
    designation: str
    department_id: int
    employment_status: EmploymentStatus
    joining_date: date


class CurrentUserResponse(BaseModel):
    """Safe user data. password_hash is deliberately not listed, so it can never leak."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: UserRole
    is_active: bool
    must_change_password: bool
    employee: EmployeeSummary | None = None


def _normalize_email(value: str) -> str:
    return value.strip().lower()


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(max_length=72)
    # Optional for older clients; when sent it must match new_password.
    confirm_new_password: str | None = Field(default=None, max_length=72)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return check_password_rules(value)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: CurrentUserResponse


class MessageResponse(BaseModel):
    message: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)
    new_password: str = Field(max_length=72)
    confirm_new_password: str = Field(max_length=72)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return check_password_rules(value)


class EmailChangeRequest(BaseModel):
    new_email: EmailStr
    current_password: str = Field(min_length=1, max_length=128)

    @field_validator("new_email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)


class EmailChangeRequested(BaseModel):
    message: str
    new_email: str
    expires_in_minutes: int


class LinkTokenRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)


class EmailChangeConfirmed(BaseModel):
    message: str
    email: str
