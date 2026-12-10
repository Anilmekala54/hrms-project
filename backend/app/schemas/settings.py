from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.core.config import WEEKDAYS


class WorkingHoursOut(BaseModel):
    timezone: str                   # from .env; shown, not editable
    work_day_start: str             # "09:00"
    work_day_end: str               # "18:00"
    late_grace_minutes: int
    min_work_hours: float
    weekly_off_days: list[str]      # ["sat", "sun"]
    updated_at: datetime | None     # None = still the .env defaults
    updated_by_name: str | None


class WorkingHoursUpdate(BaseModel):
    work_day_start: str = Field(description="24-hour HH:MM, e.g. 09:00")
    work_day_end: str = Field(description="24-hour HH:MM, later than the start")
    late_grace_minutes: int = Field(ge=0, le=120, description="0-120 minutes")
    min_work_hours: float = Field(gt=0, le=16, description="Hours, e.g. 8 or 7.5")
    weekly_off_days: list[str] = Field(description='e.g. ["sat", "sun"]; at least one working day must remain')

    @field_validator("work_day_start", "work_day_end")
    @classmethod
    def check_time(cls, value: str) -> str:
        hours, _, minutes = value.strip().partition(":")
        if not (hours.isdigit() and minutes.isdigit() and int(hours) < 24 and int(minutes) < 60 and len(minutes) == 2):
            raise ValueError("Use 24-hour time like 09:00")
        return f"{int(hours):02d}:{minutes}"

    @field_validator("min_work_hours")
    @classmethod
    def quarter_hours(cls, value: float) -> float:
        if round(value * 4) != value * 4:
            raise ValueError("Use steps of 15 minutes, e.g. 8, 7.5 or 7.75")
        return value

    @field_validator("weekly_off_days")
    @classmethod
    def check_days(cls, value: list[str]) -> list[str]:
        days = [d.strip().lower()[:3] for d in value]
        unknown = sorted(set(days) - set(WEEKDAYS))
        if unknown:
            raise ValueError(f"Unknown day(s): {', '.join(unknown)}. Use mon, tue, wed, thu, fri, sat, sun")
        if len(set(days)) >= 7:
            raise ValueError("At least one day of the week must be a working day")
        return [d for d in WEEKDAYS if d in days]   # week order, no duplicates
