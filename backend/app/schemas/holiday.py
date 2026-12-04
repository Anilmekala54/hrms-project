from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.holiday import HolidayType
from app.schemas.common import strip_text


class HolidayIn(BaseModel):
    date: date
    name: str = Field(min_length=2, max_length=100)
    type: HolidayType = HolidayType.PUBLIC

    @field_validator("name", mode="before")
    @classmethod
    def trim(cls, value):
        return strip_text(value)


class HolidayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: date
    name: str
    type: HolidayType


class HolidayList(BaseModel):
    start: date
    end: date
    today: date            # office date, to grey out past holidays
    items: list[HolidayOut]
