"""Designations: list, create, edit, and how they constrain employees."""

import pytest

from app.models import Department


@pytest.fixture
def sales(db):
    dept = Department(name="Sales", code="SALES")
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


def _create(client, headers, **body):
    return client.post("/api/designations", headers=headers, json=body)


# ------------------------------------------------------------------ create

def test_create_designation(client, admin_headers, department):
    response = _create(client, admin_headers, title="  Senior Engineer ", department_id=department.id, level="l3")
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Senior Engineer"     # trimmed
    assert body["level"] == "L3"                  # uppercased
    assert body["department"]["name"] == "Engineering"
    assert body["is_active"] is True and body["employee_count"] == 0


def test_level_is_optional(client, admin_headers, department):
    assert _create(client, admin_headers, title="Intern", department_id=department.id).json()["level"] is None


def test_duplicate_title_in_same_department(client, admin_headers, department):
    _create(client, admin_headers, title="QA Engineer", department_id=department.id)
    response = _create(client, admin_headers, title="qa engineer", department_id=department.id)
    assert response.status_code == 409
    assert "title" in response.json()["detail"]["fields"]


def test_same_title_allowed_in_another_department(client, admin_headers, department, sales):
    _create(client, admin_headers, title="Team Lead", department_id=department.id)
    assert _create(client, admin_headers, title="Team Lead", department_id=sales.id).status_code == 201


@pytest.mark.parametrize("body, field", [
    ({"title": "X"}, "title"),
    ({"title": "Valid", "level": "Senior"}, "level"),
    ({"title": "Valid", "level": "L"}, "level"),
])
def test_invalid_input(client, admin_headers, department, body, field):
    response = _create(client, admin_headers, department_id=department.id, **body)
    assert response.status_code == 422
    assert field in [e["loc"][-1] for e in response.json()["detail"]]


def test_unknown_department(client, admin_headers):
    response = _create(client, admin_headers, title="Ghost", department_id=999999)
    assert response.status_code == 422
    assert "department_id" in response.json()["detail"]["fields"]


def test_hr_can_create_employee_cannot(client, hr_headers, department, create_employee, employee_login):
    assert _create(client, hr_headers, title="Analyst", department_id=department.id).status_code == 201
    employee_headers = employee_login(create_employee())
    assert _create(client, employee_headers, title="Boss", department_id=department.id).status_code == 403


# ------------------------------------------------------------------ list

def test_list_with_counts_and_filters(client, admin_headers, department, sales, designation, create_employee, designation_for):
    create_employee()                                   # Software Engineer
    gone = create_employee()
    client.patch(f"/api/employees/{gone['id']}/status", headers=admin_headers, json={"employment_status": "inactive"})
    retired = designation_for(sales.id, "Old Role")
    client.put(f"/api/designations/{retired.id}", headers=admin_headers,
               json={"title": "Old Role", "department_id": sales.id, "is_active": False})

    everything = client.get("/api/designations", headers=admin_headers).json()
    counts = {d["title"]: d["employee_count"] for d in everything}
    assert counts["Software Engineer"] == 1            # the inactive employee is not counted

    engineering = client.get("/api/designations", headers=admin_headers, params={"department_id": department.id}).json()
    assert {d["department"]["id"] for d in engineering} == {department.id}

    active_only = client.get("/api/designations", headers=admin_headers, params={"include_inactive": False}).json()
    assert "Old Role" not in {d["title"] for d in active_only}


def test_any_signed_in_user_can_list(client, create_employee, employee_login):
    headers = employee_login(create_employee())
    assert client.get("/api/designations", headers=headers).status_code == 200
    assert client.get("/api/designations").status_code == 401


# ------------------------------------------------------------------ edit

def test_rename_and_change_level(client, admin_headers, designation, create_employee):
    e = create_employee()
    response = client.put(f"/api/designations/{designation.id}", headers=admin_headers,
                          json={"title": "Software Developer", "department_id": designation.department_id, "level": "L3"})
    assert response.status_code == 200
    assert response.json()["title"] == "Software Developer"
    # Employees holding it show the new title immediately
    assert client.get(f"/api/employees/{e['id']}", headers=admin_headers).json()["designation"] == "Software Developer"


def test_cannot_move_department_while_held(client, admin_headers, designation, sales, create_employee):
    create_employee()
    response = client.put(f"/api/designations/{designation.id}", headers=admin_headers,
                          json={"title": designation.title, "department_id": sales.id})
    assert response.status_code == 409
    assert "department_id" in response.json()["detail"]["fields"]


def test_can_move_department_when_unused(client, admin_headers, department, sales, designation_for):
    unused = designation_for(department.id, "Spare Role")
    response = client.put(f"/api/designations/{unused.id}", headers=admin_headers,
                          json={"title": "Spare Role", "department_id": sales.id})
    assert response.status_code == 200
    assert response.json()["department"]["name"] == "Sales"


def test_rename_to_existing_title_rejected(client, admin_headers, department, designation, designation_for):
    other = designation_for(department.id, "QA Engineer")
    response = client.put(f"/api/designations/{other.id}", headers=admin_headers,
                          json={"title": designation.title, "department_id": department.id})
    assert response.status_code == 409


def test_edit_unknown(client, admin_headers, department):
    response = client.put("/api/designations/999999", headers=admin_headers,
                          json={"title": "Nope", "department_id": department.id})
    assert response.status_code == 404


# ------------------------------------------------------------------ rules for employees

def test_employee_designation_must_match_department(client, admin_headers, employee_payload, sales, designation):
    response = client.post("/api/employees", headers=admin_headers,
                           json=employee_payload(department_id=sales.id, designation_id=designation.id))
    assert response.status_code == 422
    assert "designation_id" in response.json()["detail"]["fields"]


def test_inactive_designation_rules(client, admin_headers, designation, create_employee, employee_payload):
    holder = create_employee()
    client.put(f"/api/designations/{designation.id}", headers=admin_headers,
               json={"title": designation.title, "department_id": designation.department_id, "is_active": False})

    # New employees can't be given it...
    response = client.post("/api/employees", headers=admin_headers, json=employee_payload())
    assert response.status_code == 422
    assert "designation_id" in response.json()["detail"]["fields"]

    # ...but someone who already holds it can still be edited without changing it
    body = {k: holder[k] for k in ["first_name", "last_name", "email", "employee_code", "joining_date",
                                   "employment_status", "employment_type", "designation_id"]}
    body.update(department_id=holder["department"]["id"], role="employee")
    assert client.put(f"/api/employees/{holder['id']}", headers=admin_headers, json=body).status_code == 200


def test_employee_response_includes_designation(client, create_employee, designation):
    e = create_employee()
    assert (e["designation"], e["designation_id"], e["designation_level"]) == ("Software Engineer", designation.id, "L2")


def test_search_and_filter_by_designation(client, admin_headers, department, create_employee, designation_for):
    qa = designation_for(department.id, "QA Engineer")
    create_employee()
    tester = create_employee(designation_id=qa.id)

    found = client.get("/api/employees", headers=admin_headers, params={"q": "qa eng"}).json()
    assert [e["id"] for e in found["items"]] == [tester["id"]]

    filtered = client.get("/api/employees", headers=admin_headers, params={"designation_id": qa.id}).json()
    assert [e["id"] for e in filtered["items"]] == [tester["id"]]
