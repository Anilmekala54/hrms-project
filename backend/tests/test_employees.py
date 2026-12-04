"""Employee management: create, duplicates, validation, permissions, list/search,
edit, deactivate, password reset and employee self-service."""

import time
from datetime import date

import pytest

from app.models import Employee, User
from app.models.enums import UserRole
from app.services import employee_service

from .conftest import fresh


# ------------------------------------------------------------------ create

def test_create_employee_with_login_account(client, admin_headers, employee_payload, db):
    body = employee_payload(first_name=" Rohan ", last_name="Mehta", employee_code="emp-0101",
                            email="Rohan.Mehta@Example.com", phone="+91 98765 43210",
                            address="  Hyderabad  ", employment_status="active")
    response = client.post("/api/employees", json=body, headers=admin_headers)

    assert response.status_code == 201
    e = response.json()
    assert e["employee_code"] == "EMP-0101"          # uppercased
    assert e["first_name"] == "Rohan"                # trimmed
    assert e["email"] == "rohan.mehta@example.com"   # lowercased
    assert e["address"] == "Hyderabad"
    assert e["account"]["email"] == "rohan.mehta@example.com"  # login email defaults to work email
    assert e["account"]["role"] == "employee"
    assert "password_hash" not in response.text and "$2b$" not in response.text and "Welcome123" not in response.text

    user = fresh(db).query(User).filter_by(email="rohan.mehta@example.com").one()
    assert user.password_hash.startswith("$2b$")
    assert user.employee.employee_code == "EMP-0101"


def test_separate_login_email_and_manager(client, create_employee):
    manager = create_employee(first_name="Nikhil", last_name="Verma")
    e = create_employee(login_email="SNEHA.LOGIN@example.com", manager_id=manager["id"])
    assert e["account"]["email"] == "sneha.login@example.com"
    assert e["manager"]["full_name"] == "Nikhil Verma"


def test_new_employee_can_sign_in_with_temporary_password(client, create_employee, login):
    e = create_employee(temporary_password="Temp12345")
    login(e["account"]["email"], "Temp12345")


def test_next_code_suggestion(client, admin_headers, create_employee):
    assert client.get("/api/employees/next-code", headers=admin_headers).json()["employee_code"] == "EMP-0001"
    create_employee(employee_code="EMP-0110")
    create_employee(employee_code="EMP-0042")
    assert client.get("/api/employees/next-code", headers=admin_headers).json()["employee_code"] == "EMP-0111"


# ------------------------------------------------------------------ duplicates

def test_duplicate_employee_id(client, admin_headers, create_employee, employee_payload):
    create_employee(employee_code="EMP-0101")
    response = client.post("/api/employees", headers=admin_headers, json=employee_payload(employee_code="EMP-0101"))
    assert response.status_code == 409
    assert "employee_code" in response.json()["detail"]["fields"]


def test_duplicate_work_email(client, admin_headers, create_employee, employee_payload):
    create_employee(email="same@example.com")
    response = client.post("/api/employees", headers=admin_headers,
                           json=employee_payload(email="SAME@example.com", login_email="other@example.com"))
    assert response.status_code == 409
    assert "email" in response.json()["detail"]["fields"]


def test_duplicate_login_email(client, admin_headers, employee_payload):
    # admin@example.com already exists as a login account
    response = client.post("/api/employees", headers=admin_headers, json=employee_payload(login_email="admin@example.com"))
    assert response.status_code == 409
    assert "login_email" in response.json()["detail"]["fields"]


def test_several_duplicates_reported_together(client, admin_headers, create_employee, employee_payload):
    create_employee(employee_code="EMP-0101", email="same@example.com")
    response = client.post("/api/employees", headers=admin_headers,
                           json=employee_payload(employee_code="EMP-0101", email="same@example.com"))
    assert response.status_code == 409
    assert response.json()["detail"]["message"] == "Fix 2 fields to continue"


def test_failed_create_leaves_no_orphan_login(client, admin_headers, create_employee, employee_payload, db, monkeypatch):
    """Employee + user are saved in one transaction. Skip the friendly pre-checks so the
    database constraint fires mid-insert, and confirm the user row was rolled back too."""
    create_employee(employee_code="EMP-0101")
    monkeypatch.setattr(employee_service, "_check_unique", lambda *args, **kwargs: None)
    users_before = fresh(db).query(User).count()

    response = client.post("/api/employees", headers=admin_headers,
                           json=employee_payload(employee_code="EMP-0101", email="fresh@example.com"))
    assert response.status_code == 409
    assert fresh(db).query(User).count() == users_before
    assert db.query(User).filter_by(email="fresh@example.com").first() is None


# ------------------------------------------------------------------ validation

@pytest.mark.parametrize("field, value", [
    ("email", "rohan.mehta@"),
    ("employee_code", "EMP-04"),
    ("phone", "12ab"),
    ("phone", "123"),
    ("date_of_birth", "2030-01-01"),
    ("date_of_birth", str(date.today().replace(year=date.today().year - 10))),
    ("joining_date", "2099-01-01"),
    ("joining_date", "1900-01-01"),
    ("first_name", "R0han"),
    ("first_name", "   "),
    ("designation_id", 0),
    ("temporary_password", "password"),
    ("temporary_password", "a1"),
    ("role", "superuser"),
    ("employment_status", "fired"),
    ("department_id", 0),
])
def test_invalid_field_is_rejected_on_that_field(client, admin_headers, employee_payload, field, value):
    response = client.post("/api/employees", headers=admin_headers, json=employee_payload(**{field: value}))
    assert response.status_code == 422
    assert field in [error["loc"][-1] for error in response.json()["detail"]]


def test_joining_date_must_be_after_age_14(client, admin_headers, employee_payload):
    response = client.post("/api/employees", headers=admin_headers,
                           json=employee_payload(date_of_birth="2000-01-01", joining_date="2005-01-01"))
    assert response.status_code == 422


@pytest.mark.parametrize("field, value", [("department_id", 999999), ("manager_id", 999999)])
def test_unknown_department_or_manager(client, admin_headers, employee_payload, field, value):
    response = client.post("/api/employees", headers=admin_headers, json=employee_payload(**{field: value}))
    assert response.status_code == 422
    assert field in response.json()["detail"]["fields"]


# ------------------------------------------------------------------ permissions

def test_hr_cannot_create_an_admin(client, hr_headers, employee_payload):
    response = client.post("/api/employees", headers=hr_headers, json=employee_payload(role="admin"))
    assert response.status_code == 403


def test_hr_can_create_a_regular_employee(client, hr_headers, employee_payload):
    assert client.post("/api/employees", headers=hr_headers, json=employee_payload()).status_code == 201


def test_employee_is_blocked_from_admin_apis(client, create_employee, employee_login):
    me = create_employee()
    other = create_employee()
    headers = employee_login(me)
    blocked = [
        ("get", "/api/employees", None),
        ("post", "/api/employees", {}),
        ("get", "/api/employees/next-code", None),
        ("put", f"/api/employees/{me['id']}", {}),
        ("patch", f"/api/employees/{me['id']}/status", {"employment_status": "inactive"}),
        ("post", f"/api/employees/{other['id']}/reset-password", {"temporary_password": "Reset12345"}),
        ("get", f"/api/employees/{other['id']}", None),
        ("get", "/api/dashboard/admin", None),
    ]
    for method, path, body in blocked:
        kwargs = {"headers": headers, **({"json": body} if body is not None else {})}
        assert getattr(client, method)(path, **kwargs).status_code == 403, f"{method.upper()} {path}"


def test_employee_can_view_own_record(client, create_employee, employee_login):
    me = create_employee()
    response = client.get(f"/api/employees/{me['id']}", headers=employee_login(me))
    assert response.status_code == 200
    assert response.json()["employee_code"] == me["employee_code"]


def test_no_token_is_401(client):
    assert client.get("/api/employees").status_code == 401


# ------------------------------------------------------------------ list, search, filter, pagination

@pytest.fixture
def team(create_employee, client, admin_headers, db):
    from app.models import Department
    sales = Department(name="Sales")
    db.add(sales)
    db.commit()
    rohan = create_employee(first_name="Rohan", last_name="Mehta", email="rohan.mehta@example.com",
                            employee_code="EMP-0101", employment_status="active")
    sneha = create_employee(first_name="Sneha", last_name="Iyer", email="sneha.iyer@example.com",
                            employee_code="EMP-0102", department_id=sales.id)
    for last in ["Alpha", "Beta", "Gamma"]:
        create_employee(first_name="Page", last_name=last, department_id=sales.id)
    return {"rohan": rohan, "sneha": sneha, "sales_id": sales.id}


def _list(client, headers, **params):
    response = client.get("/api/employees", headers=headers, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_list_all(client, admin_headers, team):
    assert _list(client, admin_headers, page_size=100)["total"] == 5


@pytest.mark.parametrize("query, expected", [
    ("ohan Meh", ["EMP-0101"]),        # part of full name
    ("rohan mehta", ["EMP-0101"]),     # full name, any case
    ("emp-0102", ["EMP-0102"]),        # employee ID
    ("sneha.iyer@", ["EMP-0102"]),     # email
    ("%", []),                         # wildcard treated as plain text
])
def test_search(client, admin_headers, team, query, expected):
    assert [e["employee_code"] for e in _list(client, admin_headers, q=query)["items"]] == expected


def test_filters(client, admin_headers, team):
    assert _list(client, admin_headers, department_id=team["sales_id"])["total"] == 4
    assert _list(client, admin_headers, status="active")["total"] == 1
    assert _list(client, admin_headers, q="Page", department_id=team["sales_id"])["total"] == 3


def test_pagination(client, admin_headers, team):
    first = _list(client, admin_headers, q="Page", page_size=2, page=1)
    second = _list(client, admin_headers, q="Page", page_size=2, page=2)
    assert (first["total"], first["pages"], len(first["items"]), len(second["items"])) == (3, 2, 2, 1)
    assert not {e["id"] for e in first["items"]} & {e["id"] for e in second["items"]}


@pytest.mark.parametrize("params", [{"page": 0}, {"page_size": 500}, {"status": "fired"}])
def test_bad_list_parameters(client, admin_headers, params):
    assert client.get("/api/employees", headers=admin_headers, params=params).status_code == 422


# ------------------------------------------------------------------ edit

def _full(employee, **changes):
    keys = ["first_name", "last_name", "email", "phone", "date_of_birth", "gender", "address",
            "employee_code", "designation_id", "joining_date", "employment_status", "employment_type"]
    body = {k: employee[k] for k in keys}
    body.update(department_id=employee["department"]["id"],
                manager_id=employee["manager"]["id"] if employee.get("manager") else None,
                role=employee["account"]["role"])
    body.update(changes)
    return body


def test_edit_employee(client, admin_headers, create_employee, db, department, designation_for):
    e = create_employee()
    senior = designation_for(department.id, "Senior Engineer", "L3")
    response = client.put(f"/api/employees/{e['id']}", headers=admin_headers,
                          json=_full(e, designation_id=senior.id, role="hr"))
    assert response.status_code == 200
    assert response.json()["designation"] == "Senior Engineer"
    assert response.json()["account"]["role"] == "hr"
    saved = fresh(db).get(Employee, e["id"])
    assert saved.designation == "Senior Engineer" and saved.user.role == UserRole.HR


def test_promotion_applies_to_existing_session(client, admin_headers, create_employee, employee_login):
    e = create_employee()
    headers = employee_login(e)
    assert client.get("/api/employees", headers=headers).status_code == 403
    client.put(f"/api/employees/{e['id']}", headers=admin_headers, json=_full(e, role="hr"))
    assert client.get("/api/employees", headers=headers).status_code == 200


def test_edit_cannot_take_another_employees_id_or_email(client, admin_headers, create_employee):
    a, b = create_employee(), create_employee()
    assert client.put(f"/api/employees/{a['id']}", headers=admin_headers,
                      json=_full(a, employee_code=b["employee_code"])).status_code == 409
    assert client.put(f"/api/employees/{a['id']}", headers=admin_headers,
                      json=_full(a, email=b["email"])).status_code == 409


def test_reporting_loops_are_blocked(client, admin_headers, create_employee):
    a = create_employee()
    b = create_employee(manager_id=a["id"])                   # b -> a
    assert client.put(f"/api/employees/{a['id']}", headers=admin_headers,
                      json=_full(a, manager_id=b["id"])).status_code == 422   # a -> b -> a
    assert client.put(f"/api/employees/{a['id']}", headers=admin_headers,
                      json=_full(a, manager_id=a["id"])).status_code == 422   # a -> a


def test_cannot_change_own_role(client, create_employee, employee_login):
    e = create_employee(role="hr")
    headers = employee_login(e)
    response = client.put(f"/api/employees/{e['id']}", headers=headers, json=_full(e, role="employee"))
    assert response.status_code == 403


def test_edit_unknown_employee(client, admin_headers, create_employee):
    e = create_employee()
    assert client.put("/api/employees/999999", headers=admin_headers, json=_full(e)).status_code == 404


# ------------------------------------------------------------------ deactivate / reactivate

def test_deactivate_and_reactivate(client, admin_headers, create_employee, login):
    e = create_employee(temporary_password="Temp12345")
    url = f"/api/employees/{e['id']}/status"

    response = client.patch(url, headers=admin_headers, json={"employment_status": "inactive"})
    assert response.status_code == 200
    assert response.json()["account"]["is_active"] is False
    blocked = client.post("/api/auth/login", json={"email": e["account"]["email"], "password": "Temp12345"})
    assert blocked.status_code == 403

    response = client.patch(url, headers=admin_headers, json={"employment_status": "active"})
    assert response.json()["account"]["is_active"] is True
    login(e["account"]["email"], "Temp12345")


def test_inactive_employee_cannot_be_a_manager(client, admin_headers, create_employee):
    boss = create_employee()
    worker = create_employee()
    client.patch(f"/api/employees/{boss['id']}/status", headers=admin_headers, json={"employment_status": "inactive"})
    response = client.put(f"/api/employees/{worker['id']}", headers=admin_headers, json=_full(worker, manager_id=boss["id"]))
    assert response.status_code == 422


def test_cannot_deactivate_yourself(client, create_employee, employee_login):
    e = create_employee(role="hr")
    response = client.patch(f"/api/employees/{e['id']}/status", headers=employee_login(e),
                            json={"employment_status": "inactive"})
    assert response.status_code == 403


# ------------------------------------------------------------------ password reset (admin/HR)

def test_admin_resets_password(client, admin_headers, create_employee, employee_login, login):
    e = create_employee()
    old_session = employee_login(e)
    time.sleep(1.1)  # reset must be in a later second than the old token

    response = client.post(f"/api/employees/{e['id']}/reset-password", headers=admin_headers,
                           json={"temporary_password": "Reset12345"})
    assert response.status_code == 200
    assert response.json()["account"]["must_change_password"] is True
    assert client.get("/api/auth/me", headers=old_session).status_code == 401      # signed out
    assert client.post("/api/auth/login", json={"email": e["account"]["email"],
                                                "password": "MyOwnPass1"}).status_code == 401
    headers = login(e["account"]["email"], "Reset12345")
    assert client.get("/api/auth/me", headers=headers).json()["must_change_password"] is True


def test_reset_password_rules_and_permissions(client, admin_headers, hr_headers, create_employee, employee_login):
    worker = create_employee()
    boss = create_employee(role="admin")
    url = f"/api/employees/{worker['id']}/reset-password"

    assert client.post(url, headers=admin_headers, json={"temporary_password": "weak"}).status_code == 422
    assert client.post(url, headers=hr_headers, json={"temporary_password": "HrReset123"}).status_code == 200
    assert client.post(f"/api/employees/{boss['id']}/reset-password", headers=hr_headers,
                       json={"temporary_password": "HrReset123"}).status_code == 403   # HR can't reset an admin
    boss_headers = employee_login(boss)
    assert client.post(f"/api/employees/{boss['id']}/reset-password", headers=boss_headers,
                       json={"temporary_password": "Self12345"}).status_code == 403   # not your own
    assert client.post("/api/employees/999999/reset-password", headers=admin_headers,
                       json={"temporary_password": "Reset12345"}).status_code == 404


# ------------------------------------------------------------------ employee self-service

def test_employee_updates_own_contact(client, create_employee, employee_login):
    e = create_employee()
    headers = employee_login(e)
    response = client.patch("/api/profile/contact", headers=headers,
                            json={"phone": " +91 99999 11111 ", "address": " 12 MG Road "})
    assert response.status_code == 200
    assert (response.json()["phone"], response.json()["address"]) == ("+91 99999 11111", "12 MG Road")

    cleared = client.patch("/api/profile/contact", headers=headers, json={"phone": "", "address": ""}).json()
    assert cleared["phone"] is None and cleared["address"] is None


def test_self_service_cannot_change_job_details(client, create_employee, employee_login):
    e = create_employee()
    response = client.patch("/api/profile/contact", headers=employee_login(e),
                            json={"phone": "+91 99999 11111", "designation_id": 999, "employee_code": "EMP-9999"})
    assert response.status_code == 200
    assert response.json()["designation"] == "Software Engineer"
    assert response.json()["employee_code"] == e["employee_code"]


def test_self_service_validation_and_no_profile(client, admin_headers, create_employee, employee_login):
    headers = employee_login(create_employee())
    assert client.patch("/api/profile/contact", headers=headers, json={"phone": "abc"}).status_code == 422
    assert client.patch("/api/profile/contact", headers=admin_headers, json={"phone": "+91 99999 11111"}).status_code == 404
