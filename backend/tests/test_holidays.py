"""Holidays: the calendar itself, and how public holidays affect leave and attendance.
"Today" is controlled by a fake clock: Mon 7 Dec 2026, 10:00 office time."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from app.services import attendance_service

IST = ZoneInfo("Asia/Kolkata")


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    class Clock:
        def set(self, local):
            moment = datetime.fromisoformat(local).replace(tzinfo=IST)
            self.now = moment.astimezone(timezone.utc).replace(tzinfo=None)
    c = Clock()
    c.set("2026-12-07 10:00")
    monkeypatch.setattr(attendance_service, "now_utc", lambda: c.now)
    return c


def add(client, headers, day, name="Holiday", kind="public"):
    return client.post("/api/holidays", headers=headers, json={"date": day, "name": name, "type": kind})


@pytest.fixture
def worker(create_employee, employee_login):
    e = create_employee(first_name="Rohan", last_name="Mehta")
    return e, employee_login(e)


@pytest.fixture
def casual(client, admin_headers):
    return next(t["id"] for t in client.get("/api/leave/types", headers=admin_headers).json() if t["code"] == "casual")


# ------------------------------------------------------------------ the calendar

def test_add_and_list(client, admin_headers, worker):
    _, h = worker
    created = add(client, admin_headers, "2026-12-25", "  Christmas Day ")
    assert created.status_code == 201
    assert created.json() == {"id": created.json()["id"], "date": "2026-12-25", "name": "Christmas Day", "type": "public"}
    add(client, admin_headers, "2027-01-14", "Makar Sankranti", "optional")
    add(client, admin_headers, "2025-01-01", "Too old")          # outside the default range

    listing = client.get("/api/holidays", headers=h).json()      # employees can see the calendar
    assert [i["name"] for i in listing["items"]] == ["Christmas Day", "Makar Sankranti"]
    assert (listing["start"], listing["end"], listing["today"]) == ("2026-01-01", "2027-12-31", "2026-12-07")


def test_one_holiday_per_date(client, admin_headers):
    add(client, admin_headers, "2026-12-25", "Christmas Day")
    response = add(client, admin_headers, "2026-12-25", "Something else")
    assert response.status_code == 409
    assert "date" in response.json()["detail"]["fields"]


@pytest.mark.parametrize("body", [
    {"date": "2026-12-25", "name": "X"},
    {"date": "2026-12-25", "name": "Valid", "type": "festival"},
    {"date": "not-a-date", "name": "Valid"},
])
def test_validation(client, admin_headers, body):
    assert client.post("/api/holidays", headers=admin_headers, json=body).status_code == 422


def test_edit_and_delete(client, admin_headers):
    h = add(client, admin_headers, "2026-12-25", "Xmas").json()
    updated = client.put(f"/api/holidays/{h['id']}", headers=admin_headers,
                         json={"date": "2026-12-24", "name": "Christmas Eve", "type": "optional"}).json()
    assert (updated["date"], updated["name"], updated["type"]) == ("2026-12-24", "Christmas Eve", "optional")
    assert client.delete(f"/api/holidays/{h['id']}", headers=admin_headers).status_code == 204
    assert client.get("/api/holidays", headers=admin_headers).json()["items"] == []
    assert client.delete(f"/api/holidays/{h['id']}", headers=admin_headers).status_code == 404


def test_permissions(client, hr_headers, worker):
    _, h = worker
    assert add(client, hr_headers, "2026-12-25").status_code == 201
    assert add(client, h, "2026-12-31").status_code == 403
    assert client.get("/api/holidays").status_code == 401


# ------------------------------------------------------------------ leave

def test_public_holiday_not_counted_as_leave(client, admin_headers, worker, casual):
    _, h = worker
    add(client, admin_headers, "2026-12-09", "Company Day")                       # Wednesday
    add(client, admin_headers, "2026-12-10", "Optional Day", "optional")          # Thursday
    preview = client.get("/api/leave/me/preview", headers=h, params={
        "leave_type_id": casual, "start_date": "2026-12-08", "end_date": "2026-12-11"}).json()
    assert preview["days"] == 3                    # Tue, Thu, Fri: the public holiday is skipped, the optional one isn't


def test_leave_on_only_a_holiday_is_refused(client, admin_headers, worker, casual):
    _, h = worker
    add(client, admin_headers, "2026-12-09", "Company Day")
    response = client.post("/api/leave/me/requests", headers=h, json={
        "leave_type_id": casual, "start_date": "2026-12-09", "end_date": "2026-12-09", "reason": "Family function"})
    assert response.status_code == 422
    assert "public holidays" in response.json()["detail"]["fields"]["start_date"]


def test_adding_a_holiday_refunds_existing_leave(client, admin_headers, worker, casual):
    _, h = worker
    request = client.post("/api/leave/me/requests", headers=h, json={
        "leave_type_id": casual, "start_date": "2026-12-14", "end_date": "2026-12-16", "reason": "Family trip"}).json()
    assert request["days"] == 3
    holiday = add(client, admin_headers, "2026-12-15", "Founders Day").json()
    mine = client.get("/api/leave/me/requests", headers=h).json()[0]
    assert mine["days"] == 2                                                      # recalculated
    client.delete(f"/api/holidays/{holiday['id']}", headers=admin_headers)
    assert client.get("/api/leave/me/requests", headers=h).json()[0]["days"] == 3  # and back


# ------------------------------------------------------------------ attendance

def test_nobody_absent_on_a_public_holiday(client, admin_headers, worker, clock):
    _, h = worker
    add(client, admin_headers, "2026-12-08", "Company Day")
    clock.set("2026-12-08 12:00")
    today = client.get("/api/attendance/me/today", headers=h).json()
    assert (today["status"], today["holiday"], today["is_working_day"]) == ("holiday", "Company Day", False)
    daily = client.get("/api/attendance/daily", headers=admin_headers).json()
    assert (daily["rows"][0]["status"], daily["holiday"], daily["is_working_day"]) == ("holiday", "Company Day", False)
    assert client.get("/api/dashboard/admin", headers=admin_headers).json()["attendance_today"]["holiday"] == "Company Day"

    clock.set("2026-12-09 12:00")
    month = client.get("/api/attendance/me/history", headers=h, params={"month": "2026-12"}).json()
    assert {d["date"]: d["status"] for d in month["days"]}["2026-12-08"] == "holiday"
    monthly = client.get("/api/attendance/monthly", headers=admin_headers, params={"month": "2026-12"}).json()
    assert monthly["working_days_so_far"] == 6       # 1-4, 7, 9 Dec: the holiday is not a working day


def test_working_on_a_holiday_is_never_late_or_early(client, admin_headers, worker, clock):
    _, h = worker
    add(client, admin_headers, "2026-12-08", "Company Day")
    clock.set("2026-12-08 11:30"); assert client.post("/api/attendance/me/check-in", headers=h).json()["is_late"] is False
    clock.set("2026-12-08 13:00")
    done = client.post("/api/attendance/me/check-out", headers=h).json()
    assert done["is_early_departure"] is False


def test_optional_holiday_is_a_normal_working_day(client, admin_headers, worker, clock):
    add(client, admin_headers, "2026-12-08", "Optional Day", "optional")
    clock.set("2026-12-08 19:00")
    assert client.get("/api/attendance/daily", headers=admin_headers).json()["rows"][0]["status"] == "absent"
