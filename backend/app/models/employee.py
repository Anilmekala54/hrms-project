from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import EmploymentStatus, EmploymentType, Gender, enum_values
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.department import Department
    from app.models.designation import Designation
    from app.models.user import User


class Employee(TimestampMixin, Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Human-readable company ID, e.g. "EMP-0101"
    employee_code: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False
    )

    # Each employee has exactly one login account; a user belongs to at
    # most one employee (unique=True enforces the one-to-one in MySQL).
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False
    )

    # --- Personal information ---
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[Gender | None] = mapped_column(
        Enum(Gender, name="gender", values_callable=enum_values), nullable=True
    )
    address: Mapped[str | None] = mapped_column(Text, nullable=True)

    # --- Employment information ---
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    # Job title from the designations list (must belong to the same department)
    designation_id: Mapped[int] = mapped_column(
        ForeignKey("designations.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    manager_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    joining_date: Mapped[date] = mapped_column(Date, nullable=False)
    employment_status: Mapped[EmploymentStatus] = mapped_column(
        Enum(EmploymentStatus, name="employment_status", values_callable=enum_values),
        default=EmploymentStatus.PROBATION,
        nullable=False,
    )
    employment_type: Mapped[EmploymentType] = mapped_column(
        Enum(EmploymentType, name="employment_type", values_callable=enum_values),
        default=EmploymentType.FULL_TIME,
        nullable=False,
    )

    # --- Relationships ---
    user: Mapped["User"] = relationship(back_populates="employee")
    department: Mapped["Department"] = relationship(back_populates="employees")
    designation_ref: Mapped["Designation"] = relationship(back_populates="employees", lazy="joined")
    manager: Mapped["Employee | None"] = relationship(
        remote_side="Employee.id", back_populates="direct_reports"
    )
    direct_reports: Mapped[list["Employee"]] = relationship(back_populates="manager")

    __table_args__ = (
        # Speeds up the employee list filters and name search.
        Index("ix_employees_status", "employment_status"),
        Index("ix_employees_name", "last_name", "first_name"),
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def designation(self) -> str:
        """The job title text, e.g. "Senior Engineer" (kept so API responses stay simple)."""
        return self.designation_ref.title if self.designation_ref else ""

    @property
    def designation_level(self) -> str | None:
        return self.designation_ref.level if self.designation_ref else None

    def __repr__(self) -> str:
        return f"<Employee id={self.id} code={self.employee_code!r}>"
