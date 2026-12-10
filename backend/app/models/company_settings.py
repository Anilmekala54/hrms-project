"""Company-wide settings that Admin can change from the Settings page.

Only one row is used. Until the row exists (e.g. a fresh install before the
migration), the values from the backend .env file are used instead.
The time zone is NOT here on purpose: it stays in .env, because changing it
would move "today" and could put existing records on the wrong day.
"""

from datetime import time
from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import TimestampMixin


class CompanySettings(TimestampMixin, Base):
    __tablename__ = "company_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    work_day_start: Mapped[time] = mapped_column(Time, nullable=False)      # 09:00
    work_day_end: Mapped[time] = mapped_column(Time, nullable=False)        # 18:00
    late_grace_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    min_work_hours: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    weekly_off_days: Mapped[str] = mapped_column(String(30), nullable=False)  # "sat,sun"
    # Who saved the settings last (kept if that user is removed: set to NULL)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    updated_by: Mapped["User | None"] = relationship()  # noqa: F821
