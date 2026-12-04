"""Company holidays.

Public holidays: the office is closed. They are not counted as leave days, and
nobody is marked absent on them.
Optional holidays: listed for information; employees who want the day off apply
for leave as usual (so they still count as working days).
"""

import enum
from datetime import date

from sqlalchemy import Date, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import enum_values
from app.models.mixins import TimestampMixin


class HolidayType(str, enum.Enum):
    PUBLIC = "public"
    OPTIONAL = "optional"


class Holiday(TimestampMixin, Base):
    __tablename__ = "holidays"

    id: Mapped[int] = mapped_column(primary_key=True)
    # One holiday per date keeps the calendar unambiguous
    date: Mapped[date] = mapped_column(Date, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[HolidayType] = mapped_column(
        Enum(HolidayType, name="holiday_type", values_callable=enum_values),
        default=HolidayType.PUBLIC, nullable=False,
    )
