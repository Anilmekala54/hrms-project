from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.department import Department
    from app.models.employee import Employee


class Designation(TimestampMixin, Base):
    """A job title within a department, e.g. "Senior Engineer" (Engineering, L3)."""

    __tablename__ = "designations"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # Seniority level such as "L1", "L2", "L3" (optional)
    level: Mapped[str | None] = mapped_column(String(10), nullable=True)
    # Inactive designations stay on existing employees but can't be chosen for new ones
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False
    )

    department: Mapped["Department"] = relationship(back_populates="designations")
    employees: Mapped[list["Employee"]] = relationship(back_populates="designation_ref")

    __table_args__ = (
        # The same title can exist in two departments, but only once per department
        UniqueConstraint("department_id", "title", name="uq_designations_department_title"),
    )

    def __repr__(self) -> str:
        return f"<Designation id={self.id} title={self.title!r}>"
