from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.leave import LeaveStatus
from app.schemas.common import strip_text


class LeaveTypeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    days_per_year: int


class BalanceOut(BaseModel):
    leave_type: LeaveTypeOut
    allowance: int
    used: float        # approved days this year
    pending: float     # requested, waiting for a decision
    available: float   # allowance - used - pending


class BalancesOut(BaseModel):
    year: int
    balances: list[BalanceOut]


class LeavePreview(BaseModel):
    days: float
    available: float
    left_after: float


class LeaveRequestCreate(BaseModel):
    leave_type_id: int = Field(gt=0)
    start_date: date
    end_date: date
    half_day: bool = False
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason", mode="before")
    @classmethod
    def trim(cls, value):
        return strip_text(value)


class DecisionIn(BaseModel):
    note: str | None = Field(default=None, max_length=500)

    @field_validator("note", mode="before")
    @classmethod
    def trim(cls, value):
        return strip_text(value)


class LeaveEmployee(BaseModel):
    id: int
    employee_code: str
    full_name: str
    department: str


class LeaveRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    leave_type: LeaveTypeOut
    start_date: date
    end_date: date
    half_day: bool
    days: float
    reason: str
    status: LeaveStatus
    created_at: datetime
    decided_at: datetime | None
    decided_by_name: str | None
    decision_note: str | None
    employee: LeaveEmployee

    @classmethod
    def build(cls, request) -> "LeaveRequestOut":
        decider = request.decided_by
        decider_name = None
        if decider is not None:
            decider_name = decider.employee.full_name if decider.employee else decider.email
        e = request.employee
        return cls.model_validate({
            **{k: getattr(request, k) for k in (
                "id", "leave_type", "start_date", "end_date", "half_day", "days", "reason", "status",
                "created_at", "decided_at", "decision_note")},
            "decided_by_name": decider_name,
            "employee": {"id": e.id, "employee_code": e.employee_code, "full_name": e.full_name,
                         "department": e.department.name},
        })


class LeaveRequestList(BaseModel):
    counts: dict[str, int]  # per status
    total: int
    items: list[LeaveRequestOut]


class PendingCount(BaseModel):
    pending: int
