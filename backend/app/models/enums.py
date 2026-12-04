"""Fixed choices used by the models.

Each enum inherits from `str`, so values serialize cleanly to JSON
and compare equal to plain strings (UserRole.ADMIN == "admin").
"""

import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    HR = "hr"
    EMPLOYEE = "employee"


class EmploymentStatus(str, enum.Enum):
    PROBATION = "probation"
    ACTIVE = "active"
    NOTICE = "notice"
    INACTIVE = "inactive"  # deactivated / left the company


class EmploymentType(str, enum.Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERN = "intern"


class Gender(str, enum.Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


def enum_values(enum_class):
    """Store the lowercase .value in MySQL instead of the member NAME."""
    return [member.value for member in enum_class]
