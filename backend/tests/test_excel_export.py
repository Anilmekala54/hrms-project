"""Individual employee monthly Excel export: download, sheets, values, permissions.

"Today" is controlled by a fake clock: Thu 10 Dec 2026, 12:00 office time.
The test month (December 2026) contains, for one employee:
  Tue 1, Wed 2, Fri 4  -> absent           Thu 3 -> checked in, never checked out
  Mon 7                -> late (09:30-18:30, 9h worked)
  Tue 8                -> public holiday   Wed 9 -> approved casual leave
  Thu 10 (today)       -> not checked in yet (before 18:00)
  Mon 14               -> pending leave request (future)
"""

from datetime import datetime, time, timedelta, timezone
from io import BytesIO
from zoneinfo import ZoneInfo

import pytest
from openpyxl import load_workbook

from app.services import attendance_service

IST = ZoneInfo("Asia/Kolkata")
SHEETS = ["Employee Details", "Monthly Summary", "Daily Attendance", "Leave Details"]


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
def month_of_data(client, admin_headers, create_employee, employee_login, clock):
    employee = create_employee(first_name="Rohan", last_name="Mehta", joining_date="2025-06-12")
    h = employee_login(employee)
    casual = next(t["id"] for t in client.get("/api/leave/types", headers=h).json() if t["code"] == "casual")

    clock.set("2026-12-03 09:00"); client.post("/api/attendance/me/check-in", headers=h)   # never checks out
    clock.set("2026-12-07 09:30"); client.post("/api/attendance/me/check-in", headers=h)
    clock.set("2026-12-07 18:30"); client.post("/api/attendance/me/check-out", headers=h)
    client.post("/api/holidays", headers=admin_headers, json={"date": "2026-12-08", "name": "Founders Day"})
    approved = client.post("/api/leave/me/requests", headers=h, json={
        "leave_type_id": casual, "start_date": "2026-12-09", "end_date": "2026-12-09", "reason": "Family function"}).json()
    client.post(f"/api/leave/requests/{approved['id']}/approve", headers=admin_headers)
    client.post("/api/leave/me/requests", headers=h, json={
        "leave_type_id": casual, "start_date": "2026-12-14", "end_date": "2026-12-14", "reason": "Doctor visit"})
    clock.set("2026-12-10 12:00")
    return employee


def download(client, headers, employee_id, month="2026-12"):
    return client.get(f"/api/attendance/employees/{employee_id}/export", headers=headers, params={"month": month})


def values(sheet):
    """{label: value} from a two-column details sheet."""
    return {row[0]: row[1] for row in sheet.iter_rows(min_row=3, max_col=2, values_only=True) if row[0]}


def table(sheet):
    """Data rows (as lists) under the heading row of a table sheet."""
    return [list(row) for row in sheet.iter_rows(min_row=4, values_only=True)]


def test_download_headers_and_sheets(client, admin_headers, month_of_data):
    response = download(client, admin_headers, month_of_data["id"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert response.headers["content-disposition"] == \
        f'attachment; filename="attendance_{month_of_data["employee_code"]}_2026-12.xlsx"'
    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == SHEETS
    assert workbook["Daily Attendance"]["A3"].font.bold                     # bold headings


def test_employee_details_sheet(client, admin_headers, month_of_data):
    wb = load_workbook(BytesIO(download(client, admin_headers, month_of_data["id"]).content))
    details = values(wb["Employee Details"])
    assert details["Report month"] == "December 2026"
    assert details["Employee ID"] == month_of_data["id"]
    assert details["Employee code"] == month_of_data["employee_code"]
    assert details["Employee name"] == "Rohan Mehta"
    assert details["Department"] == "Engineering"
    assert details["Designation"] == "Software Engineer"
    assert details["Joining date"].date().isoformat() == "2025-06-12"


def test_employee_details_sheet_also_shows_the_summary(client, admin_headers, month_of_data):
    """The month's numbers are on the first sheet too, so they show as soon as the file opens."""
    wb = load_workbook(BytesIO(download(client, admin_headers, month_of_data["id"]).content))
    first, summary_sheet = values(wb["Employee Details"]), values(wb["Monthly Summary"])
    assert first["Attendance summary"] is None                      # the section heading
    for label in ("Total working days", "Present days", "Absent days", "Leave days", "Late arrivals",
                  "Early departures", "Missing check-out", "Average working hours"):
        assert first[label] == summary_sheet[label], label            # same numbers as sheet 2
    assert (first["Present days"], first["Absent days"], first["Late arrivals"]) == (2, 3, 1)


def test_summary_matches_the_attendance_api(client, admin_headers, month_of_data):
    wb = load_workbook(BytesIO(download(client, admin_headers, month_of_data["id"]).content))
    summary = values(wb["Monthly Summary"])
    api = client.get(f"/api/attendance/employees/{month_of_data['id']}", headers=admin_headers,
                     params={"month": "2026-12"}).json()["summary"]

    assert summary["Total working days"] == 7     # 1-4, 7, 9, 10 Dec (8 Dec is a public holiday)
    assert summary["Present days"] == api["present"] == 2
    assert summary["Absent days"] == api["absent"] == 3
    assert summary["Leave days"] == api["leave"] == 1
    assert summary["Late arrivals"] == api["late"] == 1
    assert summary["Early departures"] == api["early_departure"] == 0
    assert summary["Missing check-out"] == api["missing_checkout"] == 1
    assert summary["Average working hours"] == timedelta(hours=9)          # an h:mm duration cell


def test_daily_attendance_sheet(client, admin_headers, month_of_data):
    wb = load_workbook(BytesIO(download(client, admin_headers, month_of_data["id"]).content))
    rows = {row[0].date().isoformat(): row for row in table(wb["Daily Attendance"])}

    assert list(rows) == sorted(rows)                                        # oldest day first
    assert "2026-12-05" not in rows and "2026-12-11" not in rows             # weekend / future left out
    late = rows["2026-12-07"]
    assert late[1] == "Monday"
    assert (late[2], late[3]) == (time(9, 30), time(18, 30))
    assert late[5] == timedelta(hours=9)                                     # 9h worked (h:mm duration)
    assert late[6] == "Late" and "Late arrival" in late[7]
    assert rows["2026-12-03"][6] == "Missing check-out" and rows["2026-12-03"][3] is None
    assert rows["2026-12-08"][6] == "Holiday" and "Founders Day" in rows["2026-12-08"][7]
    assert rows["2026-12-09"][6] == "On leave" and "Approved leave" in rows["2026-12-09"][7]
    assert rows["2026-12-01"][6] == "Absent"
    assert rows["2026-12-10"][6] == "Not checked in yet"
    assert wb["Daily Attendance"]["C4"].number_format == "hh:mm"


def test_leave_details_sheet(client, admin_headers, month_of_data):
    wb = load_workbook(BytesIO(download(client, admin_headers, month_of_data["id"]).content))
    rows = table(wb["Leave Details"])
    assert [(r[0], r[1].date().isoformat(), r[3], r[4], r[5]) for r in rows] == [
        ("Casual leave", "2026-12-09", 1, "Family function", "Approved"),
        ("Casual leave", "2026-12-14", 1, "Doctor visit", "Pending"),
    ]


def test_empty_month_still_downloads(client, admin_headers, month_of_data):
    wb = load_workbook(BytesIO(download(client, admin_headers, month_of_data["id"], month="2025-01").content))
    assert values(wb["Monthly Summary"])["Total working days"] == 0          # before joining
    assert table(wb["Daily Attendance"])[0][0] == "No working days in this month for this employee."
    assert table(wb["Leave Details"])[0][0] == "No leave requests in this month."


def test_deactivated_employee_can_be_exported(client, admin_headers, month_of_data):
    client.patch(f"/api/employees/{month_of_data['id']}/status", headers=admin_headers,
                 json={"employment_status": "inactive"})
    wb = load_workbook(BytesIO(download(client, admin_headers, month_of_data["id"]).content))
    assert values(wb["Employee Details"])["Employment status"] == "Inactive"


def test_errors_and_permissions(client, admin_headers, month_of_data, employee_login):
    assert download(client, admin_headers, 999999).status_code == 404
    assert download(client, admin_headers, month_of_data["id"], month="2026-13").status_code == 422
    employee_headers = employee_login(month_of_data, temporary="MyOwnPass1", new_password="Another123")
    assert download(client, employee_headers, month_of_data["id"]).status_code == 403
    assert client.get(f"/api/attendance/employees/{month_of_data['id']}/export").status_code == 401


# ------------------------------------------------------------------ all employees, one month

ALL_SHEETS = ["Monthly Summary", "Daily Attendance", "Leave Details"]


@pytest.fixture
def two_departments(client, admin_headers, month_of_data, create_employee, employee_login, clock, db):
    """Rohan (Engineering, the December scenario above) + Sneha (Sales, present on Fri 4 Dec)."""
    from app.models import Department
    sales = Department(name="Sales", code="SALES")
    db.add(sales)
    db.commit()
    db.refresh(sales)
    sneha = create_employee(first_name="Sneha", last_name="Iyer", department_id=sales.id, joining_date="2025-01-06")
    h = employee_login(sneha)
    clock.set("2026-12-04 08:55"); client.post("/api/attendance/me/check-in", headers=h)
    clock.set("2026-12-04 18:05"); client.post("/api/attendance/me/check-out", headers=h)
    clock.set("2026-12-10 12:00")
    return {"rohan": month_of_data, "sneha": sneha, "sales_id": sales.id}


def download_all(client, headers, **params):
    return client.get("/api/attendance/monthly/export", headers=headers, params={"month": "2026-12", **params})


def test_all_download_headers_and_sheets(client, admin_headers, two_departments):
    response = download_all(client, admin_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert response.headers["content-disposition"] == 'attachment; filename="attendance_all_2026-12.xlsx"'
    wb = load_workbook(BytesIO(response.content))
    assert wb.sheetnames == ALL_SHEETS
    assert wb["Monthly Summary"]["A3"].value == "Employee code" and wb["Monthly Summary"]["A3"].font.bold
    assert "Working days so far: 7" in wb["Monthly Summary"]["A2"].value   # 1-4, 7, 9, 10 Dec (8th = holiday)


def test_all_summary_matches_monthly_report(client, admin_headers, two_departments):
    wb = load_workbook(BytesIO(download_all(client, admin_headers).content))
    sheet_rows = {r[0]: r for r in table(wb["Monthly Summary"])}
    api_rows = client.get("/api/attendance/monthly", headers=admin_headers, params={"month": "2026-12"}).json()["rows"]

    assert set(sheet_rows) == {r["employee_code"] for r in api_rows}           # same people
    for api in api_rows:                                                       # same numbers
        row = sheet_rows[api["employee_code"]]
        assert tuple(row[1:4]) == (api["full_name"], api["department"], api["designation"])
        assert tuple(row[4:10]) == (api["present"], api["absent"], api["leave"], api["late"],
                             api["early_departure"], api["missing_checkout"])
    rohan = sheet_rows[two_departments["rohan"]["employee_code"]]
    assert tuple(rohan[4:10]) == (2, 3, 1, 1, 0, 1)                                   # present, absent, leave, late, early, missing
    assert rohan[10] == timedelta(hours=9)                                     # average worked (h:mm)


def test_all_daily_sheet_matches_individual_views(client, admin_headers, two_departments):
    wb = load_workbook(BytesIO(download_all(client, admin_headers).content))
    rows = table(wb["Daily Attendance"])
    for key in ("rohan", "sneha"):
        person = two_departments[key]
        mine = [r for r in rows if r[0] == person["employee_code"]]
        api_days = client.get(f"/api/attendance/employees/{person['id']}", headers=admin_headers,
                              params={"month": "2026-12"}).json()["days"]
        assert len(mine) == len(api_days)                                      # one row per day, nothing extra
        assert [r[2].date().isoformat() for r in mine] == sorted(d["date"] for d in api_days)
    sneha_fri = next(r for r in rows if r[0] == two_departments["sneha"]["employee_code"] and r[2].day == 4)
    assert (sneha_fri[3], sneha_fri[4], sneha_fri[5], sneha_fri[8]) == ("Friday", time(8, 55), time(18, 5), "Present")


def test_all_leave_sheet(client, admin_headers, two_departments):
    wb = load_workbook(BytesIO(download_all(client, admin_headers).content))
    rows = table(wb["Leave Details"])
    code = two_departments["rohan"]["employee_code"]
    assert [(r[0], r[3], r[4].date().isoformat(), r[6], r[7]) for r in rows] == [
        (code, "Casual leave", "2026-12-09", 1, "Approved"),
        (code, "Casual leave", "2026-12-14", 1, "Pending"),
    ]


def test_all_department_filter(client, admin_headers, two_departments):
    response = download_all(client, admin_headers, department_id=two_departments["sales_id"])
    assert response.headers["content-disposition"] == 'attachment; filename="attendance_dept-SALES_2026-12.xlsx"'
    wb = load_workbook(BytesIO(response.content))
    assert [r[0] for r in table(wb["Monthly Summary"])] == [two_departments["sneha"]["employee_code"]]
    assert {r[0] for r in table(wb["Daily Attendance"])} == {two_departments["sneha"]["employee_code"]}
    assert table(wb["Leave Details"])[0][0] == "No leave requests in this month."   # Rohan's leave is Engineering
    assert wb["Monthly Summary"]["A2"].value.startswith("Sales")


def test_all_errors_and_permissions(client, admin_headers, two_departments, employee_login):
    assert download_all(client, admin_headers, department_id=999999).status_code == 404
    assert client.get("/api/attendance/monthly/export", headers=admin_headers,
                      params={"month": "2026-13"}).status_code == 422
    staff_only = employee_login(two_departments["sneha"], temporary="MyOwnPass1", new_password="Another123")
    assert download_all(client, staff_only).status_code == 403
    assert client.get("/api/attendance/monthly/export").status_code == 401
