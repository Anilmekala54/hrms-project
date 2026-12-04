"""Import every model here so Base.metadata knows about all tables.

Alembic's env.py imports this package; any new model file must be
added below or autogenerate will not see it.
"""

from app.models.department import Department
from app.models.employee import Employee
from app.models.user import User

__all__ = ["Department", "Employee", "User"]
