"""Attendance: check-in/out, breaks, statuses, history, daily/monthly reports, permissions.

A fake clock replaces the server clock, so each test says exactly what time it is
(company time zone, Asia/Kolkata by default). 7 Dec 2026 is a Monday.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from app.services import attendance_service

IST = ZoneInfo("Asia/Kolkata")


class Clock:
    def __init__(self, monkeypatch):
        self.now = None
        monkeypatch.setattr(attendance_service, "now_utc", lambda: self.now)

    def set(self, local: str):
        """clock.set("2026-12-07 09:02") -- local company time."""
        moment = datetime.fromisoformat(local).replace(tzinfo=IST)
        self.now = moment.astimezone(timezone.utc).replace(tzinfo=None)


@pytest.fixture
def clock(monkeypatch):
    return Clock(monkeypatch)


@pytest.fixture
def worker(create_employee, employee_login):
    """An employee who has replaced their temporary password: (employee, headers)."""
    employee = create_employee(first_name="Rohan", last_name="Mehta")
    return employee, employee_login(employee)


def act(client, headers, action):
    return client.post(f"/api/attendance/me/{action}", headers=headers)


def today(client, headers):
    return client.get("/api/attendance/me/today", headers=headers).json()


# ------------------------------------------------------------------ check-in / check-out

def test_check_in_on_time(client, worker, clock):
    _, h = worker
    clock.set("2026-12-07 09:02")
    response = act(client, h, "check-in")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "working"
    assert body["check_in_at"] == "2026-12-07T09:02:00+05:30"   # shown in company time
    assert body["is_late"] is False
    assert body["rules"]["work_day_start"] == "09:00"


def test_cannot_check_in_twice(client, worker, clock):
    _, h = worker
    clock.set("2026-12-07 09:02")
    act(client, h, "check-in")
    clock.set("2026-12-07 09:30")
    response = act(client, h, "check-in")
    assert response.status_code == 409
    assert "09:02" in response.json()["detail"]


@pytest.mark.parametrize("time_, late", [("09:15", False), ("09:15:01", True), ("10:42", True)])
def test_late_after_grace_period(client, worker, clock, time_, late):
    _, h = worker
    clock.set(f"2026-12-07 {time_}")
    assert act(client, h, "check-in").json()["is_late"] is late


def test_full_day_with_break(client, worker, clock):
    _, h = worker
    clock.set("2026-12-07 09:02"); act(client, h, "check-in")
    clock.set("2026-12-07 13:00")
    started = act(client, h, "break/start").json()
    assert started["status"] == "on_break" and started["on_break_since"] == "2026-12-07T13:00:00+05:30"
    clock.set("2026-12-07 13:30"); act(client, h, "break/end")
    clock.set("2026-12-07 18:10")
    done = act(client, h, "check-out").json()

    assert done["status"] == "checked_out"
    assert done["break_seconds"] == 30 * 60
    assert done["worked_seconds"] == (9 * 60 + 8 - 30) * 60   # 9h08m on site minus 30m break
    assert done["is_early_departure"] is False


def test_worked_time_is_live_and_excludes_breaks(client, worker, clock):
    _, h = worker
    clock.set("2026-12-07 09:00"); act(client, h, "check-in")
    clock.set("2026-12-07 11:00"); act(client, h, "break/start")
    clock.set("2026-12-07 11:30")
    view = today(client, h)
    assert view["worked_seconds"] == 2 * 3600      # stops counting during the break
    assert view["break_seconds"] == 30 * 60        # break keeps counting


def test_break_rules(client, worker, clock):
    _, h = worker
    clock.set("2026-12-07 09:00")
    assert act(client, h, "break/start").status_code == 409   # not checked in
    act(client, h, "check-in")
    assert act(client, h, "break/end").status_code == 409     # not on a break
    act(client, h, "break/start")
    assert act(client, h, "break/start").status_code == 409   # already on one
    act(client, h, "break/end")
    clock.set("2026-12-07 18:00"); act(client, h, "check-out")
    assert act(client, h, "check-out").status_code == 409     # already out
    assert act(client, h, "break/start").status_code == 409


def test_several_breaks_add_up(client, worker, clock):
    _, h = worker
    clock.set("2026-12-07 09:00"); act(client, h, "check-in")
    for start, end in [("11:00", "11:15"), ("13:00", "13:45")]:
        clock.set(f"2026-12-07 {start}"); act(client, h, "break/start")
        clock.set(f"2026-12-07 {end}"); act(client, h, "break/end")
    view = today(client, h)
    assert view["break_seconds"] == 60 * 60 and len(view["breaks"]) == 2


def test_check_out_during_break_ends_it(client, worker, clock):
    _, h = worker
    clock.set("2026-12-07 09:00"); act(client, h, "check-in")
    clock.set("2026-12-07 17:30"); act(client, h, "break/start")
    clock.set("2026-12-07 18:00")
    done = act(client, h, "check-out").json()
    assert done["breaks"][-1]["end_at"] == "2026-12-07T18:00:00+05:30"
    assert done["break_seconds"] == 30 * 60


def test_early_departure(client, worker, clock, admin_headers):
    _, h = worker
    clock.set("2026-12-07 09:00"); act(client, h, "check-in")
    clock.set("2026-12-07 15:05")
    assert act(client, h, "check-out").json()["is_early_departure"] is True
    row = client.get("/api/attendance/daily", headers=admin_headers, params={"date": "2026-12-07"}).json()["rows"][0]
    assert (row["status"], row["worked_minutes"]) == ("early_departure", 6 * 60 + 5)


# ------------------------------------------------------------------ missing check-out, absent, weekends

def test_forgotten_check_out_becomes_missing_next_day(client, worker, clock, admin_headers):
    _, h = worker
    clock.set("2026-12-07 09:12"); act(client, h, "check-in")
    clock.set("2026-12-08 09:00")                       # next morning
    assert today(client, h)["status"] == "not_checked_in"
    assert act(client, h, "check-out").status_code == 409   # yesterday can't be closed today
    assert act(client, h, "check-in").status_code == 200    # a new day starts normally

    monday = client.get("/api/attendance/daily", headers=admin_headers, params={"date": "2026-12-07"}).json()
    assert monday["rows"][0]["status"] == "missing_checkout"
    assert monday["rows"][0]["worked_minutes"] is None


def test_absent_and_not_yet_checked_in(client, worker, clock, admin_headers):
    clock.set("2026-12-08 10:00")
    tuesday = client.get("/api/attendance/daily", headers=admin_headers).json()
    assert tuesday["rows"][0]["status"] == "not_checked_in"       # still time to arrive
    monday = client.get("/api/attendance/daily", headers=admin_headers, params={"date": "2026-12-07"}).json()
    assert monday["rows"][0]["status"] == "absent"

    clock.set("2026-12-08 18:30")                                  # after the work day ends
    assert client.get("/api/attendance/daily", headers=admin_headers).json()["rows"][0]["status"] == "absent"


def test_weekend(client, worker, clock, admin_headers):
    _, h = worker
    clock.set("2026-12-12 11:00")                                  # Saturday
    view = today(client, h)
    assert view["status"] == "weekly_off" and view["is_working_day"] is False
    checked_in = act(client, h, "check-in").json()                 # working on a weekend is allowed
    assert checked_in["is_late"] is False                          # ...and never "late"
    clock.set("2026-12-12 13:00")
    assert act(client, h, "check-out").json()["is_early_departure"] is False


# ------------------------------------------------------------------ my history

def test_my_month(client, worker, clock):
    employee, h = worker
    days = [("2026-12-07", "09:00", "18:00"), ("2026-12-08", "10:00", "18:30"), ("2026-12-09", "09:00", "14:00")]
    for day, start, end in days:
        clock.set(f"{day} {start}"); act(client, h, "check-in")
        clock.set(f"{day} {end}"); act(client, h, "check-out")
    clock.set("2026-12-10 09:00"); act(client, h, "check-in")     # Thursday: forgot to check out
    clock.set("2026-12-14 12:00")                                  # next Monday (Friday 11th: absent)

    body = client.get("/api/attendance/me/history", headers=h, params={"month": "2026-12"}).json()
    by_date = {d["date"]: d["status"] for d in body["days"]}
    assert by_date["2026-12-07"] == "present"
    assert by_date["2026-12-08"] == "late"
    assert by_date["2026-12-09"] == "early_departure"
    assert by_date["2026-12-10"] == "missing_checkout"
    assert by_date["2026-12-11"] == "absent"
    assert by_date["2026-12-14"] == "not_checked_in"
    assert "2026-12-12" not in by_date and "2026-12-13" not in by_date   # weekend hidden
    assert "2026-12-15" not in by_date                                   # future hidden
    assert body["days"][0]["date"] == "2026-12-14"                       # newest first
    # Absent: 1-4 Dec (Tue-Fri; the employee joined earlier, so those count) + Fri 11 Dec = 5
    assert employee["joining_date"] < "2026-12-01"
    assert body["summary"] == {
        "present": 4, "late": 1, "absent": 5, "missing_checkout": 1, "early_departure": 1, "leave": 0,
        "avg_worked_minutes": round((540 + 510 + 300) / 3),
    }


def test_history_starts_at_joining_date(client, create_employee, employee_login, clock):
    e = create_employee(joining_date="2026-12-09")
    h = employee_login(e)
    clock.set("2026-12-10 12:00")
    dates = [d["date"] for d in client.get("/api/attendance/me/history", headers=h).json()["days"]]
    assert dates == ["2026-12-10", "2026-12-09"]


def test_history_range_and_bad_month(client, worker, clock):
    _, h = worker
    clock.set("2026-12-10 12:00")
    week = client.get("/api/attendance/me/history", headers=h, params={"start": "2026-12-07", "end": "2026-12-11"}).json()
    assert [d["date"] for d in week["days"]] == ["2026-12-10", "2026-12-09", "2026-12-08", "2026-12-07"]
    assert client.get("/api/attendance/me/history", headers=h, params={"month": "2026-13"}).status_code == 422
    assert client.get("/api/attendance/me/history", headers=h,
                      params={"start": "2026-01-01", "end": "2026-12-31"}).status_code == 422


# ------------------------------------------------------------------ admin reports

def test_daily_report_lists_exceptions_first(client, admin_headers, create_employee, employee_login, clock, db):
    people = {name: create_employee(first_name=name, last_name="Test") for name in ["Ann", "Ben", "Cat", "Dan"]}
    heads = {name: employee_login(e) for name, e in people.items()}
    clock.set("2026-12-07 08:55"); act(client, heads["Ann"], "check-in")      # on time
    clock.set("2026-12-07 10:42"); act(client, heads["Ben"], "check-in")      # late
    clock.set("2026-12-07 09:00"); act(client, heads["Cat"], "check-in")
    clock.set("2026-12-07 15:05"); act(client, heads["Cat"], "check-out")     # early departure
    clock.set("2026-12-07 17:58"); act(client, heads["Ann"], "check-out")
    gone = create_employee(first_name="Eve", last_name="Gone")
    client.patch(f"/api/employees/{gone['id']}/status", headers=admin_headers, json={"employment_status": "inactive"})

    clock.set("2026-12-07 19:00")
    report = client.get("/api/attendance/daily", headers=admin_headers, params={"date": "2026-12-07"}).json()
    statuses = [(r["full_name"], r["status"]) for r in report["rows"]]
    assert statuses == [("Ben Test", "late"), ("Dan Test", "absent"),
                        ("Cat Test", "early_departure"), ("Ann Test", "present")]
    assert report["counts"]["late"] == 1 and report["counts"]["absent"] == 1
    assert report["total"] == 4                                              # inactive Eve not listed
    ann = next(r for r in report["rows"] if r["full_name"] == "Ann Test")
    assert (ann["check_in_at"][11:16], ann["check_out_at"][11:16], ann["worked_minutes"]) == ("08:55", "17:58", 543)


def test_daily_report_filters_and_rules(client, admin_headers, create_employee, db, clock):
    from app.models import Department
    sales = Department(name="Sales"); db.add(sales); db.commit()
    create_employee()
    create_employee(department_id=sales.id)
    clock.set("2026-12-07 12:00")
    only_sales = client.get("/api/attendance/daily", headers=admin_headers, params={"department_id": sales.id}).json()
    assert [r["department"] for r in only_sales["rows"]] == ["Sales"]
    assert client.get("/api/attendance/daily", headers=admin_headers, params={"date": "2026-12-08"}).status_code == 422


def test_monthly_report(client, admin_headers, worker, clock):
    _, h = worker
    clock.set("2026-12-07 09:30"); act(client, h, "check-in")               # late
    clock.set("2026-12-07 18:30"); act(client, h, "check-out")
    clock.set("2026-12-08 12:00")
    report = client.get("/api/attendance/monthly", headers=admin_headers, params={"month": "2026-12"}).json()
    row = report["rows"][0]
    assert (row["full_name"], row["present"], row["late"], row["avg_worked_minutes"]) == ("Rohan Mehta", 1, 1, 540)
    assert row["absent"] == 4                                                # 1-4 Dec
    assert report["working_days_so_far"] == 6                               # 1-4, 7, 8 Dec


def test_admin_dashboard_shows_today(client, admin_headers, worker, create_employee, clock):
    _, h = worker
    create_employee()                                                       # hasn't come in
    clock.set("2026-12-07 10:00"); act(client, h, "check-in")
    today_numbers = client.get("/api/dashboard/admin", headers=admin_headers).json()["attendance_today"]
    assert today_numbers["checked_in"] == 1
    assert today_numbers["late"] == 1
    assert today_numbers["not_checked_in"] == 1


# ------------------------------------------------------------------ permissions

def test_employee_cannot_see_reports(client, worker):
    _, h = worker
    assert client.get("/api/attendance/daily", headers=h).status_code == 403
    assert client.get("/api/attendance/monthly", headers=h).status_code == 403


def test_account_without_employee_profile(client, admin_headers):
    assert client.get("/api/attendance/me/today", headers=admin_headers).status_code == 404
    assert client.post("/api/attendance/me/check-in", headers=admin_headers).status_code == 404


def test_sign_in_required(client):
    assert client.get("/api/attendance/me/today").status_code == 401
    assert client.post("/api/attendance/me/check-in").status_code == 401
    assert client.get("/api/attendance/daily").status_code == 401


def test_temporary_password_must_be_changed_first(client, create_employee, login):
    e = create_employee(temporary_password="Welcome123")
    h = login(e["account"]["email"], "Welcome123")
    assert client.post("/api/attendance/me/check-in", headers=h).status_code == 403


def test_hr_with_employee_profile_can_check_in(client, create_employee, employee_login, clock):
    hr = create_employee(role="hr")
    clock.set("2026-12-07 09:00")
    assert client.post("/api/attendance/me/check-in", headers=employee_login(hr)).status_code == 200


# ------------------------------------------------------------------ one employee's month (Admin/HR)

def test_admin_sees_employee_month_same_as_employee(client, admin_headers, worker, clock):
    employee, h = worker
    clock.set("2026-12-07 09:30"); act(client, h, "check-in")              # late
    clock.set("2026-12-07 18:30"); act(client, h, "check-out")
    clock.set("2026-12-08 12:00")

    admin_view = client.get(f"/api/attendance/employees/{employee['id']}", headers=admin_headers,
                            params={"month": "2026-12"})
    assert admin_view.status_code == 200
    body = admin_view.json()
    assert body["month"] == "2026-12"
    assert body["employee"]["employee_code"] == employee["employee_code"]
    assert body["employee"]["full_name"] == "Rohan Mehta"
    assert body["employee"]["employment_status"] == employee["employment_status"]

    # Same days and totals as the employee's own "My Attendance" (no second calculation)
    own_view = client.get("/api/attendance/me/history", headers=h, params={"month": "2026-12"}).json()
    assert body["days"] == own_view["days"]
    assert body["summary"] == own_view["summary"]
    assert body["summary"]["late"] == 1


def test_employee_month_includes_deactivated_employee(client, admin_headers, worker, clock):
    employee, h = worker
    clock.set("2026-12-07 09:00"); act(client, h, "check-in")
    clock.set("2026-12-07 18:00"); act(client, h, "check-out")
    client.patch(f"/api/employees/{employee['id']}/status", headers=admin_headers,
                 json={"employment_status": "inactive"})
    clock.set("2026-12-08 12:00")
    body = client.get(f"/api/attendance/employees/{employee['id']}", headers=admin_headers,
                      params={"month": "2026-12"}).json()
    assert body["employee"]["employment_status"] == "inactive"
    assert {d["date"]: d["status"] for d in body["days"]}["2026-12-07"] == "present"


def test_employee_month_before_joining_is_empty(client, admin_headers, create_employee, clock):
    e = create_employee(joining_date="2026-12-01")
    clock.set("2026-12-08 12:00")
    body = client.get(f"/api/attendance/employees/{e['id']}", headers=admin_headers,
                      params={"month": "2026-11"}).json()
    assert body["days"] == [] and body["summary"]["absent"] == 0


def test_employee_month_errors_and_permissions(client, admin_headers, worker, clock):
    employee, h = worker
    clock.set("2026-12-08 12:00")
    url = f"/api/attendance/employees/{employee['id']}"
    assert client.get("/api/attendance/employees/999999", headers=admin_headers).status_code == 404
    assert client.get(url, headers=admin_headers, params={"month": "2026-13"}).status_code == 422
    assert client.get(url, headers=admin_headers, params={"month": "december"}).status_code == 422
    assert client.get(url, headers=h).status_code == 403          # employees can't use the admin view
    assert client.get(url).status_code == 401                      # sign-in required
    assert client.get(url, headers=admin_headers).json()["month"] == "2026-12"   # default: this month
