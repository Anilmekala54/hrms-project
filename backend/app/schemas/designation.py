import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import strip_text

LEVEL_PATTERN = re.compile(r"^L\d{1,2}$")


class DesignationCreate(BaseModel):
    title: str = Field(min_length=2, max_length=100)
    department_id: int = Field(gt=0)
    level: str | None = Field(default=None, max_length=10, description='e.g. "L2"')

    @field_validator("title", "level", mode="before")
    @classmethod
    def trim(cls, value):
        return strip_text(value)

    @field_validator("level")
    @classmethod
    def check_level(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.upper()
        if not LEVEL_PATTERN.match(value):
            raise ValueError("Use a level like L1, L2 or L3")
        return value


class DesignationUpdate(DesignationCreate):
    is_active: bool = True


class DepartmentRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class DesignationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    level: str | None
    is_active: bool
    department: DepartmentRef
    employee_count: int = 0  # employees who are not inactive
    created_at: datetime
