"""Validation of the attendance settings in .env."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

BASE = {"database_url": "mysql+pymysql://u:p@localhost/hrms_db", "jwt_secret_key": "x" * 64}


def make(**overrides):
    return Settings(_env_file=None, **{**BASE, **overrides})


def test_defaults():
    s = make()
    assert (s.attendance_timezone, s.work_day_start, s.work_day_end) == ("Asia/Kolkata", "09:00", "18:00")
    assert (s.late_grace_minutes, s.min_work_hours, s.weekly_off_days) == (15, 8, "sat,sun")


def test_values_are_normalised():
    s = make(work_day_start="9:5", weekly_off_days=" Friday, SAT ")
    assert s.work_day_start == "09:05"
    assert s.weekly_off_days == "fri,sat"


@pytest.mark.parametrize("bad", [
    {"attendance_timezone": "Mars/Base"},
    {"work_day_start": "25:00"},
    {"work_day_start": "nine"},
    {"work_day_start": "18:00", "work_day_end": "09:00"},
    {"weekly_off_days": "sat,funday"},
    {"late_grace_minutes": -5},
    {"min_work_hours": 0},
])
def test_bad_values_stop_the_app(bad):
    with pytest.raises(ValidationError):
        make(**bad)
