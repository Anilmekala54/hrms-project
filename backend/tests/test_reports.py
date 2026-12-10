"""Reports: attendance report totals, per-department rows, date ranges and permissions.

"Today" is a fake clock: Thu 10 Dec 2026, 12:00 office time.
Range used below: Tue 1 - Wed 9 Dec 2026 = 7 working days (1, 2, 3, 4, 7, 8, 9).

Rohan (Engineering):  1 Dec in, no check-out   2 Dec late (09:30-18:30)
                      9 Dec approved leave      3, 4, 7, 8 Dec absent
Sneha (Sales):        1, 3, 4 Dec on time       2, 7, 8, 9 Dec absent
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from app.models import Department
from app.services import attendance_service

IST = ZoneInfo("Asia/Kolkata")
RANGE = {"start": "2026-12-01", "end": "2026-12-09"}


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        def set(self, local):
            moment = datetime.fromisoformat(local).replace(tzinfo=IST)
            self.now = moment.astimezone(timezone.utc).replace(tzinfo=None)
    c = Clock()
    monkeypatch.setattr(attendance_service, "now_utc", lambda: c.now)
    return c


@pytest.fixture
def team(client, admin_headers, create_employee, employee_login, clock, db):
    sales = Department(name="Sales", code="SALES")
    db.add(sales)
    db.commit()
    db.refresh(sales)

    rohan = create_employee(first_name="Rohan", last_name="Mehta", joining_date="2025-06-12")
    sneha = create_employee(first_name="Sneha", last_name="Iyer", joining_date="2025-01-06", department_id=sales.id)
    r, s = employee_login(rohan), employee_login(sneha)

    def day(headers, check_in, check_out=None):
        clock.set(check_in)
        client.post("/api/attendance/me/check-in", headers=headers)
        if check_out:
            clock.set(check_out)
            client.post("/api/attendance/me/check-out", headers=headers)

    day(r, "2026-12-01 09:00")                                   # never checks out
    day(r, "2026-12-02 09:30", "2026-12-02 18:30")               # late
    for d in ("01", "03", "04"):
        day(s, f"2026-12-{d} 08:55", f"2026-12-{d} 18:05")

    casual = next(t["id"] for t in client.get("/api/leave/types", headers=r).json() if t["code"] == "casual")
    leave = client.post("/api/leave/me/requests", headers=r, json={
        "leave_type_id": casual, "start_date": "2026-12-09", "end_date": "2026-12-09", "reason": "Family function"}).json()
    client.post(f"/api/leave/requests/{leave['id']}/approve", headers=admin_headers)

    clock.set("2026-12-10 12:00")
    return {"rohan": rohan, "sneha": sneha, "sales_id": sales.id, "engineering_id": rohan["department"]["id"]}


def report(client, headers, **params):
    return client.get("/api/reports/attendance", headers=headers, params=params)


def test_totals_and_rate(client, admin_headers, team):
    body = report(client, admin_headers, **RANGE).json()
    assert (body["start"], body["end"], body["working_days"]) == ("2026-12-01", "2026-12-09", 7)
    s = body["summary"]
    assert s["employees"] == 2
    assert (s["present"], s["absent"], s["leave"]) == (5, 8, 1)       # Rohan 2 + Sneha 3 present
    assert (s["late"], s["missing_checkout"], s["early_departure"]) == (1, 1, 0)
    assert s["attendance_rate"] == 38.5                                 # 5 / (5 + 8), leave not counted


def test_department_rows(client, admin_headers, team):
    rows = {r["department"]: r for r in report(client, admin_headers, **RANGE).json()["departments"]}
    assert list(rows) == ["Engineering", "Sales"]                       # sorted by name
    eng, sales = rows["Engineering"], rows["Sales"]
    assert (eng["employees"], eng["present"], eng["absent"], eng["leave"], eng["late"]) == (1, 2, 4, 1, 1)
    assert eng["attendance_rate"] == 33.3                               # 2 / 6
    assert (sales["employees"], sales["present"], sales["absent"], sales["late"]) == (1, 3, 4, 0)
    assert sales["attendance_rate"] == 42.9                             # 3 / 7


def test_department_filter(client, admin_headers, team):
    body = report(client, admin_headers, department_id=team["sales_id"], **RANGE).json()
    assert [r["department"] for r in body["departments"]] == ["Sales"]
    assert body["summary"]["employees"] == 1 and body["summary"]["attendance_rate"] == 42.9


def test_default_range_matches_monthly_attendance(client, admin_headers, team):
    """No dates = this month, and the totals equal the Attendance page's monthly rows."""
    body = report(client, admin_headers).json()
    assert (body["start"], body["end"]) == ("2026-12-01", "2026-12-31")
    monthly = client.get("/api/attendance/monthly", headers=admin_headers, params={"month": "2026-12"}).json()["rows"]
    for key in ("present", "absent", "late", "missing_checkout", "early_departure", "leave"):
        assert body["summary"][key] == sum(row[key] for row in monthly), key


def test_nobody_expected_gives_no_rate(client, admin_headers, team):
    weekend = report(client, admin_headers, start="2026-12-05", end="2026-12-06").json()   # Sat-Sun
    assert weekend["working_days"] == 0 and weekend["summary"]["attendance_rate"] is None


@pytest.mark.parametrize("params", [
    {"start": "2026-12-09", "end": "2026-12-01"},      # end before start
    {"start": "2026-01-01", "end": "2026-12-31"},      # more than 92 days
    {"start": "2026-12-01"},                           # only one date
    {"start": "2026-13-01", "end": "2026-12-31"},      # not a date
])
def test_bad_ranges(client, admin_headers, team, params):
    assert report(client, admin_headers, **params).status_code == 422


def test_errors_and_permissions(client, admin_headers, hr_headers, team, employee_login):
    assert report(client, hr_headers, **RANGE).status_code == 200                       # HR may
    assert report(client, admin_headers, department_id=999999, **RANGE).status_code == 404
    staff = employee_login(team["sneha"], temporary="MyOwnPass1", new_password="Another123")
    assert report(client, staff, **RANGE).status_code == 403                             # employees can't
    assert client.get("/api/reports/attendance").status_code == 401


# ------------------------------------------------------------------ employee report
#
# December 2026, two departments:
#   Asha    Engineering  joined 12 Jun 2025  active     full-time
#   Bala    Engineering  joined  2 Dec 2026  probation  intern       <- new joiner
#   Chitra  Sales        joined  4 Dec 2026  active     contract     <- new joiner
#   Dev     Sales        joined  1 Jan 2024  notice     part-time
#   Esha    Sales        joined  1 Mar 2023  deactivated

DEC = {"start": "2026-12-01", "end": "2026-12-31"}


@pytest.fixture
def people(client, admin_headers, create_employee, db):
    sales = Department(name="Sales", code="SALES")
    db.add(sales)
    db.commit()
    db.refresh(sales)
    add = lambda first, **extra: create_employee(first_name=first, last_name="Rao", **extra)  # noqa: E731
    asha = add("Asha", joining_date="2025-06-12", employment_status="active", employment_type="full_time")
    bala = add("Bala", joining_date="2026-12-02", employment_status="probation", employment_type="intern")
    chitra = add("Chitra", joining_date="2026-12-04", employment_status="active", employment_type="contract",
                 department_id=sales.id)
    add("Dev", joining_date="2024-01-01", employment_status="notice", employment_type="part_time", department_id=sales.id)
    esha = add("Esha", joining_date="2023-03-01", employment_status="active", department_id=sales.id)
    response = client.patch(f"/api/employees/{esha['id']}/status", headers=admin_headers,
                            json={"employment_status": "inactive"})
    assert response.status_code == 200, response.text
    return {"asha": asha, "bala": bala, "chitra": chitra, "sales_id": sales.id}


def people_report(client, headers, **params):
    return client.get("/api/reports/employees", headers=headers, params=params)


def test_people_summary_and_types(client, admin_headers, people):
    body = people_report(client, admin_headers, **DEC).json()
    assert (body["start"], body["end"]) == ("2026-12-01", "2026-12-31")
    assert body["summary"] == {"headcount": 4, "joined": 2, "probation": 1, "notice": 1, "deactivated": 1}
    assert {t["employment_type"]: t["headcount"] for t in body["by_type"]} == \
        {"full_time": 1, "part_time": 1, "contract": 1, "intern": 1}          # deactivated Esha not counted


def test_people_departments_and_joiners(client, admin_headers, people):
    body = people_report(client, admin_headers, **DEC).json()
    rows = {r["department"]: r for r in body["departments"]}
    assert list(rows) == ["Engineering", "Sales"]
    assert {k: rows["Engineering"][k] for k in ("headcount", "joined", "probation", "notice", "deactivated")} == \
        {"headcount": 2, "joined": 1, "probation": 1, "notice": 0, "deactivated": 0}
    assert {k: rows["Sales"][k] for k in ("headcount", "joined", "probation", "notice", "deactivated")} == \
        {"headcount": 2, "joined": 1, "probation": 0, "notice": 1, "deactivated": 1}

    joiners = body["joiners"]
    assert [j["employee_id"] for j in joiners] == [people["bala"]["id"], people["chitra"]["id"]]   # oldest first
    bala = joiners[0]
    assert (bala["full_name"], bala["department"], bala["joining_date"]) == ("Bala Rao", "Engineering", "2026-12-02")
    assert (bala["employment_status"], bala["employment_type"]) == ("probation", "intern")
    assert bala["employee_code"] == people["bala"]["employee_code"] and bala["designation"]


def test_people_earlier_range_ignores_later_joiners(client, admin_headers, people):
    body = people_report(client, admin_headers, start="2026-11-01", end="2026-11-30").json()
    assert body["summary"] == {"headcount": 2, "joined": 0, "probation": 0, "notice": 1, "deactivated": 1}
    assert body["joiners"] == []


def test_people_department_filter(client, admin_headers, people):
    body = people_report(client, admin_headers, department_id=people["sales_id"], **DEC).json()
    assert [r["department"] for r in body["departments"]] == ["Sales"]
    assert body["summary"] == {"headcount": 2, "joined": 1, "probation": 0, "notice": 1, "deactivated": 1}
    assert [j["employee_id"] for j in body["joiners"]] == [people["chitra"]["id"]]


def test_people_report_is_read_only(client, admin_headers, people):
    before = client.get(f"/api/employees/{people['asha']['id']}", headers=admin_headers).json()
    people_report(client, admin_headers, **DEC)
    assert client.get(f"/api/employees/{people['asha']['id']}", headers=admin_headers).json() == before


@pytest.mark.parametrize("params", [
    {"start": "2026-12-31", "end": "2026-12-01"},
    {"start": "2026-01-01", "end": "2026-12-31"},
    {"end": "2026-12-31"},
])
def test_people_bad_ranges(client, admin_headers, params):
    assert people_report(client, admin_headers, **params).status_code == 422


def test_people_errors_and_permissions(client, admin_headers, hr_headers, people, employee_login):
    assert people_report(client, hr_headers, **DEC).status_code == 200
    assert people_report(client, admin_headers, department_id=999999, **DEC).status_code == 404
    assert people_report(client, employee_login(people["asha"]), **DEC).status_code == 403
    assert client.get("/api/reports/employees").status_code == 401
