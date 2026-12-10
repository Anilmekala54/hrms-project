"""Shared test setup.

SAFETY: tests never touch your real database. Before the app is imported,
DATABASE_URL is switched to a separate test database:
    hrms_db  ->  hrms_test        (or TEST_DATABASE_URL if you set one)
The run stops if that database name does not end in "_test".
Every table is emptied after each test.

Run from the backend folder:   pytest
"""

import itertools
import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import make_url

# ---------------------------------------------------------------- 1. point the app at the test DB
BACKEND_DIR = Path(__file__).resolve().parents[1]
_env = {**dotenv_values(BACKEND_DIR / ".env"), **os.environ}
_main_url = make_url(_env["DATABASE_URL"])
_test_url = make_url(
    _env.get("TEST_DATABASE_URL")
    or _main_url.set(database=f"{_main_url.database}_test").render_as_string(hide_password=False)
)
if not (_test_url.database or "").endswith("_test"):
    raise SystemExit(f"Refusing to run tests: database '{_test_url.database}' does not end in '_test'.")

os.environ["DATABASE_URL"] = _test_url.render_as_string(hide_password=False)
os.environ["BCRYPT_ROUNDS"] = "4"  # fast hashing for tests only
os.environ["SQL_ECHO"] = "false"
# Never send real email from tests, whatever backend/.env says. Tests that need
# email use the `outbox` fixture (test_account_security.py), which captures messages.
os.environ["SMTP_ENABLED"] = "false"
os.environ["RATE_LIMIT_ENABLED"] = "true"
os.environ["FRONTEND_URL"] = "http://127.0.0.1:5173"

# ---------------------------------------------------------------- 2. now it is safe to import the app
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, select, text  # noqa: E402

import app.models  # noqa: E402,F401  (registers all tables)
from app.core.security import hash_password  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Department, Designation, User  # noqa: E402
from app.models.enums import UserRole  # noqa: E402
from app.services.leave_service import ensure_default_types  # noqa: E402

assert engine.url.database == _test_url.database, "App is not using the test database"

DEFAULT_PASSWORD = "Passw0rd1"
KEEP_TABLES = {"leave_types"}  # reference data, created once per test run


@pytest.fixture(scope="session", autouse=True)
def test_database():
    """Create the test database (if needed) and a fresh schema for this run."""
    server = create_engine(_test_url.set(database=""))
    with server.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{_test_url.database}` CHARACTER SET utf8mb4"))
    server.dispose()

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        ensure_default_types(session)  # Casual 12, Sick 8, Paid 18 (as the migration creates)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables():
    """Each test starts with empty tables (and the default .env attendance rules)."""
    from app.services.attendance_service import reset_rules_cache
    reset_rules_cache()
    yield
    reset_rules_cache()
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in reversed(Base.metadata.sorted_tables):
            if table.name in KEEP_TABLES:
                continue
            # DELETE is much faster than TRUNCATE for the few rows a test creates
            conn.execute(text(f"DELETE FROM `{table.name}`"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))


@pytest.fixture(autouse=True)
def no_real_smtp(monkeypatch):
    """Second safety net: any attempt to open a real SMTP connection fails the test."""
    import smtplib

    def refuse(*args, **kwargs):
        raise AssertionError("A test tried to open a real SMTP connection")

    monkeypatch.setattr(smtplib, "SMTP", refuse)
    monkeypatch.setattr(smtplib, "SMTP_SSL", refuse)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db():
    """A session for setting up data and checking results directly in MySQL.

    MySQL's default isolation ("repeatable read") means an open transaction keeps
    seeing an old snapshot. Call fresh(db) before reading what an API call saved.
    """
    session = SessionLocal()
    yield session
    session.close()


def fresh(session):
    """End the session's current snapshot so the next query sees the latest data."""
    session.rollback()
    return session


# ---------------------------------------------------------------- helpers as fixtures

@pytest.fixture
def make_user(db):
    """Create a login account directly in the database (no employee record)."""

    def _make(email, role=UserRole.ADMIN, password=DEFAULT_PASSWORD, is_active=True, must_change_password=False):
        user = User(
            email=email,
            password_hash=hash_password(password),
            role=role,
            is_active=is_active,
            must_change_password=must_change_password,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    return _make


@pytest.fixture
def login(client):
    """login(email, password) -> Authorization headers."""

    def _login(email, password=DEFAULT_PASSWORD):
        response = client.post("/api/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login


@pytest.fixture
def admin_headers(make_user, login):
    make_user("admin@example.com", UserRole.ADMIN)
    return login("admin@example.com")


@pytest.fixture
def hr_headers(make_user, login):
    make_user("hr@example.com", UserRole.HR)
    return login("hr@example.com")


@pytest.fixture
def department(db):
    dept = Department(name="Engineering", code="ENG")
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


@pytest.fixture
def designation_for(db):
    """designation_for(department_id, title="Staff") -> that designation, created if needed."""

    def _for(department_id, title="Staff", level=None):
        found = db.scalar(select(Designation).where(
            Designation.department_id == department_id, Designation.title == title
        ))
        if found:
            return found
        created = Designation(title=title, department_id=department_id, level=level)
        db.add(created)
        db.commit()
        db.refresh(created)
        return created

    return _for


@pytest.fixture
def designation(department, designation_for):
    """The default designation: Software Engineer (L2) in Engineering."""
    return designation_for(department.id, "Software Engineer", "L2")


# Automatic IDs start at EMP-5001 so they never collide with the IDs some
# tests set by hand (EMP-0101, EMP-0110, ...).
_numbers = itertools.count(5001)


@pytest.fixture
def employee_payload(db, designation, designation_for):
    """employee_payload(**overrides) -> a valid POST /api/employees body with unique ID and email.
    If only department_id is overridden, a designation from that department is picked."""

    def _payload(**overrides):
        n = next(_numbers)
        body = {
            "first_name": "Test",
            "last_name": f"Person{chr(65 + n % 26)}",
            "email": f"employee{n}@example.com",
            "employee_code": f"EMP-{n:04d}",
            "department_id": designation.department_id,
            "designation_id": designation.id,
            "joining_date": "2025-06-12",
            "temporary_password": "Welcome123",
        }
        other_department = overrides.get("department_id")
        if other_department and "designation_id" not in overrides and db.get(Department, other_department):
            body["designation_id"] = designation_for(other_department).id
        body.update(overrides)
        return body

    return _payload


@pytest.fixture
def create_employee(client, admin_headers, employee_payload):
    """create_employee(**overrides) -> created employee JSON (via the API, as admin)."""

    def _create(headers=None, **overrides):
        response = client.post("/api/employees", json=employee_payload(**overrides), headers=headers or admin_headers)
        assert response.status_code == 201, response.text
        return response.json()

    return _create


@pytest.fixture
def employee_login(client, login):
    """Sign in as a newly created employee and replace the temporary password.
    Returns headers that can use the app."""

    def _login(employee, temporary="Welcome123", new_password="MyOwnPass1"):
        headers = login(employee["account"]["email"], temporary)
        response = client.post(
            "/api/auth/change-password",
            json={"current_password": temporary, "new_password": new_password},
            headers=headers,
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login
