"""Login, current user, token checks, change password and the forced first-login change."""

import time

import pytest
from jose import jwt

from app.core.config import settings
from app.models import User
from app.models.enums import UserRole

from .conftest import DEFAULT_PASSWORD, fresh


# ------------------------------------------------------------------ login

def test_login_returns_token_and_safe_user(client, make_user):
    make_user("admin@example.com")
    response = client.post("/api/auth/login", json={"email": "admin@example.com", "password": DEFAULT_PASSWORD})

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "admin@example.com"
    assert body["user"]["role"] == "admin"
    assert "password_hash" not in response.text
    assert "$2b$" not in response.text


def test_login_email_is_case_insensitive_and_trimmed(client, make_user):
    make_user("admin@example.com")
    response = client.post("/api/auth/login", json={"email": "  ADMIN@Example.com ", "password": DEFAULT_PASSWORD})
    assert response.status_code == 200


@pytest.mark.parametrize("email, password", [
    ("admin@example.com", "wrong-password"),   # wrong password
    ("nobody@example.com", DEFAULT_PASSWORD),  # unknown email
])
def test_bad_credentials_get_the_same_message(client, make_user, email, password):
    make_user("admin@example.com")
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


@pytest.mark.parametrize("body", [
    {"email": "not-an-email", "password": "x"},
    {"email": "a@example.com", "password": ""},
    {"email": "a@example.com"},
])
def test_login_input_validation(client, body):
    assert client.post("/api/auth/login", json=body).status_code == 422


def test_deactivated_account_cannot_log_in(client, make_user):
    make_user("gone@example.com", UserRole.EMPLOYEE, is_active=False)
    response = client.post("/api/auth/login", json={"email": "gone@example.com", "password": DEFAULT_PASSWORD})
    assert response.status_code == 403


def test_login_records_last_login(client, make_user, db):
    user = make_user("admin@example.com")
    assert user.last_login_at is None
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": DEFAULT_PASSWORD})
    assert fresh(db).get(User, user.id).last_login_at is not None


# ------------------------------------------------------------------ /me and tokens

def test_me_returns_current_user(client, admin_headers):
    response = client.get("/api/auth/me", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "admin@example.com"
    assert response.json()["employee"] is None


def _token(**claims):
    now = int(time.time())
    payload = {"sub": "1", "type": "access", "iat": now, "exp": now + 60, **claims}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


@pytest.mark.parametrize("headers", [
    {},                                                        # no token
    {"Authorization": "Bearer abc.def.ghi"},                   # garbage
    {"Authorization": "Bearer " + _token(exp=int(time.time()) - 5)},  # expired
    {"Authorization": "Bearer " + jwt.encode({"sub": "1", "type": "access", "iat": int(time.time()),
                                              "exp": int(time.time()) + 60}, "y" * 40, algorithm="HS256")},  # forged
])
def test_me_rejects_missing_or_bad_tokens(client, make_user, headers):
    make_user("admin@example.com")
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_tampered_token_is_rejected(client, admin_headers):
    token = admin_headers["Authorization"]
    tampered = {"Authorization": token[:-2] + ("aa" if not token.endswith("aa") else "bb")}
    assert client.get("/api/auth/me", headers=tampered).status_code == 401


def test_deactivating_a_user_invalidates_their_existing_token(client, admin_headers, db):
    db.query(User).filter_by(email="admin@example.com").update({"is_active": False})
    db.commit()
    assert client.get("/api/auth/me", headers=admin_headers).status_code == 401


# ------------------------------------------------------------------ change password

def _change(client, headers, current, new):
    return client.post("/api/auth/change-password", headers=headers,
                       json={"current_password": current, "new_password": new})


def test_change_password_wrong_current(client, admin_headers):
    response = _change(client, admin_headers, "wrong", "NewPass123")
    assert response.status_code == 400
    assert "current_password" in response.json()["detail"]["fields"]


def test_change_password_must_differ(client, admin_headers):
    response = _change(client, admin_headers, DEFAULT_PASSWORD, DEFAULT_PASSWORD)
    assert response.status_code == 422
    assert "new_password" in response.json()["detail"]["fields"]


@pytest.mark.parametrize("weak", ["short1", "lettersonly", "12345678"])
def test_change_password_rules(client, admin_headers, weak):
    assert _change(client, admin_headers, DEFAULT_PASSWORD, weak).status_code == 422


def test_change_password_signs_out_old_tokens(client, admin_headers, login):
    time.sleep(1.1)  # the change must happen in a later second than the old token
    response = _change(client, admin_headers, DEFAULT_PASSWORD, "NewPass123")
    assert response.status_code == 200
    new_headers = {"Authorization": f"Bearer {response.json()['access_token']}"}

    assert client.get("/api/auth/me", headers=admin_headers).status_code == 401  # old token
    assert client.get("/api/auth/me", headers=new_headers).status_code == 200    # new token
    assert client.post("/api/auth/login", json={"email": "admin@example.com", "password": DEFAULT_PASSWORD}).status_code == 401
    login("admin@example.com", "NewPass123")  # new password works


# ------------------------------------------------------------------ forced change after a temporary password

def test_new_employee_must_change_temporary_password(client, create_employee, login):
    employee = create_employee(temporary_password="Welcome123")
    assert employee["account"]["must_change_password"] is True

    headers = login(employee["account"]["email"], "Welcome123")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200 and me.json()["must_change_password"] is True

    # Everything else is refused until the password is changed
    for method, path in [("get", "/api/dashboard/employee"), ("get", f"/api/employees/{employee['id']}"),
                         ("patch", "/api/profile/contact")]:
        response = getattr(client, method)(path, headers=headers, **({"json": {}} if method == "patch" else {}))
        assert response.status_code == 403
        assert response.json()["detail"]["code"] == "password_change_required"

    changed = _change(client, headers, "Welcome123", "MyOwnPass1")
    assert changed.status_code == 200
    assert changed.json()["user"]["must_change_password"] is False
    new_headers = {"Authorization": f"Bearer {changed.json()['access_token']}"}
    assert client.get("/api/dashboard/employee", headers=new_headers).status_code == 200
