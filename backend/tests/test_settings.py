"""Settings: working hours and attendance policy.

Without a saved row the .env values are used (09:00-18:00, 15 min grace, 8 h, Sat/Sun off).
"Today" is a fake clock in December 2026 (Mon 7 Dec unless a test moves it).
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from app.services import attendance_service

IST = ZoneInfo("Asia/Kolkata")
URL = "/api/settings/working-hours"
DEFAULTS = {"work_day_start": "09:00", "work_day_end": "18:00", "late_grace_minutes": 15,
            "min_work_hours": 8.0, "weekly_off_days": ["sat", "sun"]}


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    class Clock:
        def set(self, local):
            moment = datetime.fromisoformat(local).replace(tzinfo=IST)
            self.now = moment.astimezone(timezone.utc).replace(tzinfo=None)
    c = Clock()
    c.set("2026-12-07 08:00")
    monkeypatch.setattr(attendance_service, "now_utc", lambda: c.now)
    return c


def save(client, headers, **changes):
    return client.put(URL, headers=headers, json={**DEFAULTS, **changes})


def test_defaults_come_from_env(client, admin_headers, hr_headers):
    for headers in (admin_headers, hr_headers):                      # HR can view
        body = client.get(URL, headers=headers).json()
        assert {k: body[k] for k in DEFAULTS} == DEFAULTS
        assert body["timezone"] == "Asia/Kolkata"
        assert body["updated_at"] is None and body["updated_by_name"] is None


def test_admin_saves_and_everyone_sees_it(client, admin_headers, hr_headers):
    response = save(client, admin_headers, work_day_start="10:00", work_day_end="19:00", late_grace_minutes=10,
                    min_work_hours=7.5, weekly_off_days=["Sun", "sat", "sun"])
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["work_day_start"], body["work_day_end"], body["late_grace_minutes"], body["min_work_hours"]) == \
        ("10:00", "19:00", 10, 7.5)
    assert body["weekly_off_days"] == ["sat", "sun"]                  # cleaned: week order, no duplicates
    assert body["updated_by_name"] == "admin@example.com" and body["updated_at"]
    assert client.get(URL, headers=hr_headers).json() == body


def test_new_start_time_decides_late(client, admin_headers, create_employee, employee_login, clock):
    """A 10:10 check-in is late with 09:00 + 15 min, but on time once the day starts at 10:00."""
    h = employee_login(create_employee())
    save(client, admin_headers, work_day_start="10:00", work_day_end="19:00")
    clock.set("2026-12-07 10:10")
    today = client.post("/api/attendance/me/check-in", headers=h).json()
    assert today["is_late"] is False
    assert today["rules"]["work_day_start"] == "10:00"


def test_saved_late_marks_do_not_change(client, admin_headers, create_employee, employee_login, clock):
    h = employee_login(create_employee())
    clock.set("2026-12-07 09:30")
    assert client.post("/api/attendance/me/check-in", headers=h).json()["is_late"] is True
    save(client, admin_headers, work_day_start="10:00", work_day_end="19:00")
    clock.set("2026-12-08 12:00")
    days = client.get("/api/attendance/me/history", headers=h, params={"month": "2026-12"}).json()["days"]
    assert next(d for d in days if d["date"] == "2026-12-07")["is_late"] is True   # kept as saved


def test_weekly_off_change_applies_to_past_days(client, admin_headers, create_employee):
    """Past Saturdays become working days (and so absences) when Saturday is no longer off."""
    create_employee(joining_date="2025-06-12")
    saturday = {"date": "2026-12-05"}
    assert client.get("/api/attendance/daily", headers=admin_headers, params=saturday).json()["is_working_day"] is False
    save(client, admin_headers, weekly_off_days=["sun"])
    day = client.get("/api/attendance/daily", headers=admin_headers, params=saturday).json()
    assert day["is_working_day"] is True and day["counts"]["absent"] == 1


@pytest.mark.parametrize("changes, field", [
    ({"work_day_start": "18:00", "work_day_end": "09:00"}, "work_day_end"),       # ends before it starts
    ({"work_day_start": "09:00", "work_day_end": "15:00"}, "min_work_hours"),    # 8 h needed in a 6 h day
])
def test_rules_that_need_both_fields(client, admin_headers, changes, field):
    response = save(client, admin_headers, **changes)
    assert response.status_code == 422
    assert field in response.json()["detail"]["fields"]


@pytest.mark.parametrize("changes", [
    {"work_day_start": "9am"},
    {"work_day_end": "25:00"},
    {"late_grace_minutes": -1},
    {"late_grace_minutes": 200},
    {"min_work_hours": 0},
    {"min_work_hours": 7.3},                                       # not a 15-minute step
    {"weekly_off_days": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]},
    {"weekly_off_days": ["funday"]},
])
def test_bad_values(client, admin_headers, changes):
    assert save(client, admin_headers, **changes).status_code == 422
    assert client.get(URL, headers=admin_headers).json()["updated_at"] is None     # nothing saved


def test_only_admin_saves(client, admin_headers, hr_headers, create_employee, employee_login):
    assert save(client, hr_headers).status_code == 403
    staff = employee_login(create_employee())
    assert client.get(URL, headers=staff).status_code == 403
    assert save(client, staff).status_code == 403
    assert client.get(URL).status_code == 401
    assert client.put(URL, json=DEFAULTS).status_code == 401
    assert client.get(URL, headers=admin_headers).json()["updated_at"] is None
