"""Leave: types, balances, day counting, requests, decisions, and how approved leave
shows up in attendance. "Today" is controlled by a fake clock: Mon 7 Dec 2026, 10:00."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from app.models import LeaveType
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


@pytest.fixture
def types(client, admin_headers):
    return {t["code"]: t["id"] for t in client.get("/api/leave/types", headers=admin_headers).json()}


@pytest.fixture
def worker(create_employee, employee_login):
    e = create_employee(first_name="Rohan", last_name="Mehta")
    return e, employee_login(e)


def apply(client, headers, type_id, start, end, half_day=False, reason="Family function"):
    return client.post("/api/leave/me/requests", headers=headers, json={
        "leave_type_id": type_id, "start_date": start, "end_date": end, "half_day": half_day, "reason": reason})


def balance(client, headers, code):
    rows = client.get("/api/leave/me/balances", headers=headers).json()["balances"]
    return next(b for b in rows if b["leave_type"]["code"] == code)


# ------------------------------------------------------------------ types, balances, counting

def test_default_types_and_balances(client, worker, types):
    _, h = worker
    assert set(types) == {"casual", "sick", "paid"}
    allowances = {b["leave_type"]["code"]: b["available"] for b in client.get("/api/leave/me/balances", headers=h).json()["balances"]}
    assert allowances == {"casual": 12, "sick": 8, "paid": 18}


@pytest.mark.parametrize("start, end, half, days", [
    ("2026-12-08", "2026-12-10", False, 3),     # Tue-Thu
    ("2026-12-11", "2026-12-14", False, 2),     # Fri-Mon: weekend not counted
    ("2026-12-09", "2026-12-09", True, 0.5),    # half day
])
def test_preview_counts_working_days(client, worker, types, start, end, half, days):
    _, h = worker
    body = client.get("/api/leave/me/preview", headers=h, params={
        "leave_type_id": types["casual"], "start_date": start, "end_date": end, "half_day": half}).json()
    assert (body["days"], body["available"], body["left_after"]) == (days, 12, 12 - days)


@pytest.mark.parametrize("start, end, half, field", [
    ("2026-12-10", "2026-12-08", False, "end_date"),     # end before start
    ("2026-12-08", "2026-12-09", True, "half_day"),      # half day over two dates
    ("2026-12-12", "2026-12-13", False, "start_date"),   # only weekend days
    ("2026-12-30", "2027-01-02", False, "end_date"),     # crosses the year
    ("2026-09-01", "2026-09-01", False, "start_date"),   # more than 60 days back
])
def test_bad_dates(client, worker, types, start, end, half, field):
    _, h = worker
    response = apply(client, h, types["casual"], start, end, half)
    assert response.status_code == 422
    assert field in response.json()["detail"]["fields"]


@pytest.mark.parametrize("body, field", [
    ({"reason": "abc"}, "reason"),            # too short (design: at least 5 characters)
    ({"reason": "    "}, "reason"),
    ({"leave_type_id": 0}, "leave_type_id"),
])
def test_input_validation(client, worker, types, body, field):
    _, h = worker
    payload = {"leave_type_id": types["casual"], "start_date": "2026-12-08", "end_date": "2026-12-08", "reason": "Valid", **body}
    response = client.post("/api/leave/me/requests", headers=h, json=payload)
    assert response.status_code == 422
    assert field in [e["loc"][-1] for e in response.json()["detail"]]


# ------------------------------------------------------------------ applying

def test_apply_reserves_balance(client, worker, types):
    _, h = worker
    response = apply(client, h, types["casual"], "2026-12-14", "2026-12-16")
    assert response.status_code == 201
    body = response.json()
    assert (body["status"], body["days"], body["leave_type"]["name"]) == ("pending", 3, "Casual leave")
    b = balance(client, h, "casual")
    assert (b["used"], b["pending"], b["available"]) == (0, 3, 9)


def test_overlap_is_refused(client, worker, types):
    _, h = worker
    apply(client, h, types["casual"], "2026-12-14", "2026-12-16")
    response = apply(client, h, types["sick"], "2026-12-16", "2026-12-17")
    assert response.status_code == 409
    assert "start_date" in response.json()["detail"]["fields"]
    assert apply(client, h, types["sick"], "2026-12-17", "2026-12-17").status_code == 201


def test_cannot_request_more_than_balance(client, worker, types):
    _, h = worker
    response = apply(client, h, types["sick"], "2026-12-08", "2026-12-18")   # 9 working days, 8 allowed
    assert response.status_code == 422
    assert "Only 8 day(s) of sick leave left" in response.json()["detail"]["fields"]["leave_type_id"]


def test_past_leave_allowed_within_60_days(client, worker, types):
    _, h = worker
    assert apply(client, h, types["sick"], "2026-12-03", "2026-12-04", reason="Fever").status_code == 201


def test_cancel_own_pending(client, worker, types, create_employee, employee_login):
    _, h = worker
    request = apply(client, h, types["casual"], "2026-12-14", "2026-12-14").json()
    response = client.post(f"/api/leave/me/requests/{request['id']}/cancel", headers=h)
    assert response.status_code == 200 and response.json()["status"] == "cancelled"
    assert balance(client, h, "casual")["available"] == 12
    assert client.post(f"/api/leave/me/requests/{request['id']}/cancel", headers=h).status_code == 409

    other = employee_login(create_employee())
    mine = apply(client, h, types["casual"], "2026-12-15", "2026-12-15").json()
    assert client.post(f"/api/leave/me/requests/{mine['id']}/cancel", headers=other).status_code == 404


def test_history_newest_first(client, worker, types):
    _, h = worker
    apply(client, h, types["casual"], "2026-12-14", "2026-12-14")
    apply(client, h, types["sick"], "2026-12-08", "2026-12-08", reason="Fever")
    history = client.get("/api/leave/me/requests", headers=h).json()
    assert [r["start_date"] for r in history] == ["2026-12-14", "2026-12-08"]


# ------------------------------------------------------------------ decisions

def test_admin_list_counts_and_filter(client, admin_headers, worker, types):
    _, h = worker
    apply(client, h, types["casual"], "2026-12-14", "2026-12-14")
    second = apply(client, h, types["sick"], "2026-12-08", "2026-12-08", reason="Fever").json()
    client.post(f"/api/leave/requests/{second['id']}/reject", headers=admin_headers)

    everything = client.get("/api/leave/requests", headers=admin_headers).json()
    assert everything["counts"] == {"pending": 1, "approved": 0, "rejected": 1, "cancelled": 0}
    assert everything["total"] == 2
    pending = client.get("/api/leave/requests", headers=admin_headers, params={"status": "pending"}).json()["items"]
    assert [p["employee"]["full_name"] for p in pending] == ["Rohan Mehta"]
    assert client.get("/api/leave/pending-count", headers=admin_headers).json() == {"pending": 1}


def test_approve_and_reject(client, admin_headers, worker, types):
    _, h = worker
    a = apply(client, h, types["casual"], "2026-12-14", "2026-12-15").json()
    b = apply(client, h, types["paid"], "2026-12-21", "2026-12-21").json()

    approved = client.post(f"/api/leave/requests/{a['id']}/approve", headers=admin_headers).json()
    assert approved["status"] == "approved" and approved["decided_by_name"] == "admin@example.com"
    rejected = client.post(f"/api/leave/requests/{b['id']}/reject", headers=admin_headers,
                           json={"note": "  Year-end release week  "}).json()
    assert (rejected["status"], rejected["decision_note"]) == ("rejected", "Year-end release week")

    casual = balance(client, h, "casual")
    assert (casual["used"], casual["pending"], casual["available"]) == (2, 0, 10)
    assert balance(client, h, "paid")["available"] == 18                 # rejected days are returned
    assert client.post(f"/api/leave/requests/{a['id']}/reject", headers=admin_headers).status_code == 409


def test_cannot_decide_own_leave(client, create_employee, employee_login, types):
    hr = create_employee(role="hr")
    h = employee_login(hr)
    request = apply(client, h, types["casual"], "2026-12-14", "2026-12-14").json()
    assert client.post(f"/api/leave/requests/{request['id']}/approve", headers=h).status_code == 403


def test_hr_cannot_decide_admin_leave(client, create_employee, employee_login, hr_headers, types):
    boss = create_employee(role="admin")
    request = apply(client, employee_login(boss), types["casual"], "2026-12-14", "2026-12-14").json()
    assert client.post(f"/api/leave/requests/{request['id']}/approve", headers=hr_headers).status_code == 403


def test_approval_rechecks_balance(client, admin_headers, worker, types, db):
    _, h = worker
    request = apply(client, h, types["sick"], "2026-12-14", "2026-12-16").json()   # 3 days
    sick = db.get(LeaveType, types["sick"])
    sick.days_per_year = 2                                                          # allowance cut meanwhile
    db.commit()
    try:
        assert client.post(f"/api/leave/requests/{request['id']}/approve", headers=admin_headers).status_code == 409
    finally:
        sick.days_per_year = 8   # leave types are shared by all tests: put it back
        db.commit()


def test_employee_cannot_manage_leave(client, worker):
    _, h = worker
    assert client.get("/api/leave/requests", headers=h).status_code == 403
    assert client.post("/api/leave/requests/1/approve", headers=h).status_code == 403
    assert client.get("/api/leave/pending-count", headers=h).status_code == 403
    assert client.get("/api/leave/me/balances").status_code == 401


# ------------------------------------------------------------------ attendance and dashboard

def test_approved_leave_shows_in_attendance(client, admin_headers, worker, types, clock):
    _, h = worker
    request = apply(client, h, types["casual"], "2026-12-08", "2026-12-08").json()     # Tuesday
    client.post(f"/api/leave/requests/{request['id']}/approve", headers=admin_headers)

    clock.set("2026-12-08 11:00")
    assert client.get("/api/attendance/me/today", headers=h).json()["status"] == "on_leave"
    daily = client.get("/api/attendance/daily", headers=admin_headers).json()
    assert daily["rows"][0]["status"] == "on_leave" and daily["counts"]["on_leave"] == 1
    assert client.get("/api/dashboard/admin", headers=admin_headers).json()["attendance_today"]["on_leave"] == 1

    clock.set("2026-12-09 12:00")
    month = client.get("/api/attendance/me/history", headers=h, params={"month": "2026-12"}).json()
    assert {d["date"]: d["status"] for d in month["days"]}["2026-12-08"] == "on_leave"
    assert month["summary"]["leave"] == 1
    monthly = client.get("/api/attendance/monthly", headers=admin_headers, params={"month": "2026-12"}).json()
    assert monthly["rows"][0]["leave"] == 1


def test_pending_leave_does_not_excuse_absence(client, admin_headers, worker, types, clock):
    _, h = worker
    apply(client, h, types["casual"], "2026-12-08", "2026-12-08")                     # never approved
    clock.set("2026-12-09 12:00")
    row = client.get("/api/attendance/daily", headers=admin_headers, params={"date": "2026-12-08"}).json()["rows"][0]
    assert row["status"] == "absent"


def test_half_day_leave_halves_minimum_hours(client, admin_headers, worker, types, clock):
    _, h = worker
    request = apply(client, h, types["casual"], "2026-12-08", "2026-12-08", half_day=True).json()
    client.post(f"/api/leave/requests/{request['id']}/approve", headers=admin_headers)
    clock.set("2026-12-08 09:00"); client.post("/api/attendance/me/check-in", headers=h)
    clock.set("2026-12-08 13:05"); done = client.post("/api/attendance/me/check-out", headers=h).json()
    assert done["is_early_departure"] is False                                       # 4h05m >= 4h


def test_dashboard_pending_panel(client, admin_headers, worker, types):
    _, h = worker
    for start in ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"]:
        apply(client, h, types["casual"], start, start)
    data = client.get("/api/dashboard/admin", headers=admin_headers).json()
    assert data["pending_leave_count"] == 5
    assert len(data["pending_leave"]) == 4


# ------------------------------------------------------------------ one employee, seen by Admin/HR

def test_staff_sees_employee_balances(client, admin_headers, hr_headers, worker, types):
    e, h = worker
    a = apply(client, h, types["casual"], "2026-12-14", "2026-12-15").json()
    apply(client, h, types["paid"], "2026-12-21", "2026-12-21")
    client.post(f"/api/leave/requests/{a['id']}/approve", headers=admin_headers)

    for headers in (admin_headers, hr_headers):
        body = client.get(f"/api/leave/employees/{e['id']}/balances", headers=headers).json()
        assert body == client.get("/api/leave/me/balances", headers=h).json()    # same as the employee's own view
    rows = {b["leave_type"]["code"]: b for b in body["balances"]}
    assert (rows["casual"]["used"], rows["casual"]["pending"], rows["casual"]["available"]) == (2, 0, 10)
    assert (rows["paid"]["used"], rows["paid"]["pending"], rows["paid"]["available"]) == (0, 1, 17)

    other_year = client.get(f"/api/leave/employees/{e['id']}/balances", headers=admin_headers,
                            params={"year": 2025}).json()
    assert other_year["year"] == 2025 and all(b["used"] == 0 for b in other_year["balances"])


def test_staff_sees_employee_requests(client, admin_headers, worker, types, create_employee, employee_login):
    e, h = worker
    first = apply(client, h, types["casual"], "2026-12-14", "2026-12-14").json()
    second = apply(client, h, types["sick"], "2026-12-21", "2026-12-21", reason="Fever").json()
    client.post(f"/api/leave/requests/{first['id']}/reject", headers=admin_headers, json={"note": "Busy week"})
    other = create_employee(first_name="Sneha", last_name="Iyer")
    apply(client, employee_login(other), types["casual"], "2026-12-16", "2026-12-16")   # not Rohan's

    rows = client.get(f"/api/leave/employees/{e['id']}/requests", headers=admin_headers).json()
    assert [r["id"] for r in rows] == [second["id"], first["id"]]                       # only Rohan's, newest first
    assert (rows[0]["reason"], rows[0]["status"], rows[0]["days"]) == ("Fever", "pending", 1)
    assert (rows[1]["status"], rows[1]["decided_by_name"], rows[1]["decision_note"]) == \
        ("rejected", "admin@example.com", "Busy week")
    assert client.get(f"/api/leave/employees/{other['id']}/requests", headers=admin_headers).json()[0]["employee"]["id"] == other["id"]


def test_employee_leave_endpoints_errors_and_permissions(client, admin_headers, worker):
    e, h = worker
    for path in ("balances", "requests"):
        assert client.get(f"/api/leave/employees/999999/{path}", headers=admin_headers).status_code == 404
        assert client.get(f"/api/leave/employees/{e['id']}/{path}", headers=h).status_code == 403   # employees can't
        assert client.get(f"/api/leave/employees/{e['id']}/{path}").status_code == 401
    assert client.get(f"/api/leave/employees/{e['id']}/balances", headers=admin_headers,
                      params={"year": 1999}).status_code == 422
