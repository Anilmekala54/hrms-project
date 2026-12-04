"""Attendance: one record per employee per working day, plus its breaks.

All timestamps are stored in UTC (from the server's clock, never the browser).
`work_date` is the calendar day in the company time zone (ATTENDANCE_TIMEZONE).
"""

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.employee import Employee


class Attendance(TimestampMixin, Base):
    __tablename__ = "attendance"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    check_in_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    check_out_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # Filled in at check-out. Breaks are unpaid, so they are not in worked_minutes.
    worked_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    break_minutes: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    # Decided at check-in: after work start + grace period on a working day
    is_late: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0", nullable=False)

    employee: Mapped["Employee"] = relationship()
    breaks: Mapped[list["AttendanceBreak"]] = relationship(
        back_populates="attendance",
        cascade="all, delete-orphan",
        order_by="AttendanceBreak.start_at",
        lazy="selectin",
    )

    __table_args__ = (
        # One check-in per person per day (also stops double-clicks creating two)
        UniqueConstraint("employee_id", "work_date", name="uq_attendance_employee_day"),
        Index("ix_attendance_work_date", "work_date"),
    )

    @property
    def open_break(self) -> "AttendanceBreak | None":
        return next((b for b in self.breaks if b.end_at is None), None)


class AttendanceBreak(Base):
    __tablename__ = "attendance_breaks"

    id: Mapped[int] = mapped_column(primary_key=True)
    attendance_id: Mapped[int] = mapped_column(
        ForeignKey("attendance.id", ondelete="CASCADE"), nullable=False, index=True
    )
    start_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    attendance: Mapped["Attendance"] = relationship(back_populates="breaks")
