"""Admin and employee dashboards: numbers must come from the database."""

from datetime import date

from app.models import Department


def test_empty_dashboard(client, admin_headers):
    response = client.get("/api/dashboard/admin", headers=admin_headers)
    assert response.status_code == 200
    stats = response.json()["stats"]
    assert stats["total_employees"] == 0
    assert stats["department_count"] == 0
    assert response.json()["recent_employees"] == []


def test_admin_dashboard_numbers(client, admin_headers, create_employee, department, db):
    sales = Department(name="Sales")
    empty = Department(name="Empty")
    db.add_all([sales, empty])
    db.commit()
    this_month = date.today().replace(day=1).isoformat()

    plan = [
        ("active", department.id, "2024-01-10"),
        ("active", department.id, this_month),
        ("probation", department.id, this_month),
        ("notice", department.id, "2023-05-01"),
        ("active", sales.id, "2022-02-02"),
        ("inactive", sales.id, "2021-03-03"),
    ]
    created = [create_employee(employment_status=s, department_id=d, joining_date=j) for s, d, j in plan]

    data = client.get("/api/dashboard/admin", headers=admin_headers).json()
    stats = data["stats"]
    assert stats["total_employees"] == 6
    assert stats["active_employees"] == 5      # active + probation + notice
    assert stats["inactive_employees"] == 1
    assert stats["department_count"] == 3
    assert stats["joined_this_month"] == 2
    assert stats["by_status"] == {"probation": 1, "active": 3, "notice": 1, "inactive": 1}

    counts = {d["name"]: d["employee_count"] for d in data["departments"]}
    assert counts == {"Engineering": 4, "Sales": 1, "Empty": 0}
    assert [d["employee_count"] for d in data["departments"]] == [4, 1, 0]   # biggest first

    recent = [e["id"] for e in data["recent_employees"]]
    assert recent == [e["id"] for e in reversed(created)][:5]                 # newest first, max 5


def test_deactivation_shows_immediately(client, admin_headers, create_employee):
    e = create_employee()
    client.patch(f"/api/employees/{e['id']}/status", headers=admin_headers, json={"employment_status": "inactive"})
    stats = client.get("/api/dashboard/admin", headers=admin_headers).json()["stats"]
    assert (stats["active_employees"], stats["inactive_employees"]) == (0, 1)


def test_employee_dashboard_shows_only_own_profile(client, create_employee, employee_login):
    me = create_employee(first_name="Rohan")
    other = create_employee()
    headers = employee_login(me)

    response = client.get("/api/dashboard/employee", headers=headers, params={"employee_id": other["id"]})
    assert response.status_code == 200
    body = response.json()
    assert body["greeting_name"] == "Rohan"
    assert body["profile"]["employee_code"] == me["employee_code"]   # query param ignored
    assert body["profile"]["department"]["name"] == "Engineering"
    assert "$2b$" not in response.text and "password_hash" not in response.text


def test_dashboard_permissions(client, admin_headers, create_employee, employee_login):
    headers = employee_login(create_employee())
    assert client.get("/api/dashboard/admin", headers=headers).status_code == 403
    assert client.get("/api/dashboard/employee", headers=admin_headers).status_code == 404  # admin has no profile
    assert client.get("/api/dashboard/admin").status_code == 401
    assert client.get("/api/dashboard/employee").status_code == 401
