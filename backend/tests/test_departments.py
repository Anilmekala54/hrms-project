"""Department list and create."""

import pytest


def test_create_department(client, admin_headers):
    response = client.post("/api/departments", headers=admin_headers,
                           json={"name": " Engineering ", "code": "eng", "description": "Builds things"})
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Engineering"
    assert body["code"] == "ENG"  # uppercased
    assert body["employee_count"] == 0


def test_hr_can_create_department(client, hr_headers):
    assert client.post("/api/departments", headers=hr_headers, json={"name": "Sales"}).status_code == 201


@pytest.mark.parametrize("second", [{"name": "engineering"}, {"name": "Other", "code": "ENG"}])
def test_duplicate_name_or_code_rejected(client, admin_headers, second):
    client.post("/api/departments", headers=admin_headers, json={"name": "Engineering", "code": "ENG"})
    response = client.post("/api/departments", headers=admin_headers, json=second)
    assert response.status_code == 409
    assert response.json()["detail"]["fields"]


@pytest.mark.parametrize("body", [{"name": "X"}, {"name": ""}, {"name": "Valid", "code": "bad code!"}])
def test_invalid_department_input(client, admin_headers, body):
    assert client.post("/api/departments", headers=admin_headers, json=body).status_code == 422


def test_employee_cannot_create_department(client, create_employee, employee_login):
    headers = employee_login(create_employee())
    assert client.post("/api/departments", headers=headers, json={"name": "Nope"}).status_code == 403


def test_any_signed_in_user_can_list_departments(client, create_employee, employee_login):
    headers = employee_login(create_employee())
    response = client.get("/api/departments", headers=headers)
    assert response.status_code == 200
    assert [d["name"] for d in response.json()] == ["Engineering"]


def test_list_requires_sign_in(client):
    assert client.get("/api/departments").status_code == 401


def test_employee_count_excludes_inactive(client, admin_headers, create_employee):
    create_employee()
    gone = create_employee()
    client.patch(f"/api/employees/{gone['id']}/status", headers=admin_headers, json={"employment_status": "inactive"})
    departments = client.get("/api/departments", headers=admin_headers).json()
    assert departments[0]["employee_count"] == 1
