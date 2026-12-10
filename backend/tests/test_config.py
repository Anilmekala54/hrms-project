"""Production safety checks in app/core/config.py and the health endpoints."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

GOOD_PRODUCTION = {
    "environment": "production",
    "database_url": "mysql+pymysql://hrms:secret@localhost/hrms_db",
    "jwt_secret_key": "x" * 64,
    "bcrypt_rounds": 12,
    "cors_origins": "https://hrms.example.com",
    "sql_echo": False,
}


def make(**overrides):
    # _env_file=None: ignore backend/.env so only these values count
    return Settings(_env_file=None, **{**GOOD_PRODUCTION, **overrides})


def test_valid_production_settings_hide_docs():
    settings = make()
    assert settings.is_production
    assert settings.docs_enabled is False
    assert make(enable_api_docs=True).docs_enabled is True


def test_development_shows_docs_by_default():
    assert make(environment="development", cors_origins="http://localhost:5173").docs_enabled is True


@pytest.mark.parametrize("unsafe", [
    {"bcrypt_rounds": 4},
    {"cors_origins": "http://localhost:5173"},
    {"cors_origins": "https://hrms.example.com,http://127.0.0.1:5173"},
    {"sql_echo": True},
    {"jwt_secret_key": "too-short"},
])
def test_production_refuses_unsafe_settings(unsafe):
    with pytest.raises(ValidationError):
        make(**unsafe)


def test_health_endpoints(client):
    assert client.get("/health").json() == {"status": "healthy"}
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_api_responses_are_never_cached(client, admin_headers):
    """The installed app (PWA) and browsers must not keep copies of API data."""
    for response in (client.get("/api/auth/me", headers=admin_headers),
                     client.get("/api/auth/me"),                                   # errors too
                     client.post("/api/auth/login", json={"email": "admin@example.com", "password": "x"})):
        assert response.headers["cache-control"] == "no-store"
    assert "no-store" not in client.get("/health").headers.get("cache-control", "")
