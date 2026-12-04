import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import strip_text

CODE_PATTERN = re.compile(r"^[A-Z0-9-]{2,20}$")


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    code: str | None = Field(default=None, max_length=20)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("name", "code", "description", mode="before")
    @classmethod
    def trim(cls, value):
        return strip_text(value)

    @field_validator("code")
    @classmethod
    def check_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.upper()
        if not CODE_PATTERN.match(value):
            raise ValueError("Use 2-20 letters, numbers or hyphens, e.g. ENG")
        return value


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    code: str | None
    description: str | None
    is_active: bool
    employee_count: int = 0  # employees who are not inactive
    created_at: datetime
