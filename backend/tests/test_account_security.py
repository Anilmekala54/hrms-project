"""Admin account security: change password, change sign-in email, forgot/reset
password, rate limits, SMTP handling and the emergency recovery script.

No real email is sent: the `outbox` fixture turns SMTP "on" and captures
messages instead of delivering them.
"""

import builtins
import getpass
import hashlib
import logging
import re
import smtplib
import threading
from datetime import timedelta

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select, update

from app.core.config import Settings, settings
from app.core.security import utc_now_seconds
from app.database import SessionLocal
from app.models import AccountToken, User
from app.models.enums import UserRole
from app.services import account_recovery, email_service, rate_limit
from app.models.account_token import TokenPurpose
from scripts import reset_admin_password

from .conftest import DEFAULT_PASSWORD, fresh

ADMIN = "admin@example.com"
NEW_PASSWORD = "BrandNew123"
NEW_EMAIL = "new.admin@example.com"


# ---------------------------------------------------------------- helpers

@pytest.fixture
def outbox(monkeypatch):
    """SMTP enabled, but messages are collected here instead of being sent."""
    sent = []
    monkeypatch.setattr(settings, "smtp_enabled", True)
    monkeypatch.setattr(settings, "smtp_from_email", "hrms@example.com")
    monkeypatch.setattr(email_service, "_deliver", sent.append)
    return sent


def token_from(message) -> str:
    text = message.get_body(("plain",)).get_content()
    return re.search(r"#token=([A-Za-z0-9_-]+)", text).group(1)


def bearer(response) -> dict:
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def sign_in(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def change_password(client, headers, current=DEFAULT_PASSWORD, new=NEW_PASSWORD, confirm=None):
    return client.post("/api/auth/change-password", headers=headers, json={
        "current_password": current, "new_password": new, "confirm_new_password": confirm or new})


def request_email(client, headers, new_email=NEW_EMAIL, password=DEFAULT_PASSWORD):
    return client.post("/api/auth/change-email/request", headers=headers,
                       json={"new_email": new_email, "current_password": password})


def verify_email(client, token):
    return client.post("/api/auth/change-email/verify", json={"token": token})


def forgot(client, email=ADMIN):
    return client.post("/api/auth/forgot-password", json={"email": email})


def reset(client, token, new=NEW_PASSWORD, confirm=None):
    return client.post("/api/auth/reset-password", json={
        "token": token, "new_password": new, "confirm_new_password": confirm or new})


def expire_all_links(db):
    db.execute(update(AccountToken).values(expires_at=utc_now_seconds() - timedelta(seconds=1)))
    db.commit()


# ================================================================ A. change password

def test_change_password_signs_out_at_once_and_notifies(client, admin_headers, outbox):
    response = change_password(client, admin_headers)
    assert response.status_code == 200, response.text
    # Same second as the old token: still signed out (token_version)
    assert client.get("/api/auth/me", headers=admin_headers).status_code == 401
    assert client.get("/api/auth/me", headers=bearer(response)).status_code == 200
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 401
    assert sign_in(client, ADMIN, NEW_PASSWORD).status_code == 200
    assert len(outbox) == 1 and outbox[0]["To"] == ADMIN
    assert "password was changed" in outbox[0]["Subject"]


def test_change_password_confirmation_must_match(client, admin_headers):
    response = change_password(client, admin_headers, confirm="Different123")
    assert response.status_code == 422
    assert "confirm_new_password" in response.json()["detail"]["fields"]
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 200      # unchanged


def test_change_password_rejects_over_72_bytes(client, admin_headers):
    assert change_password(client, admin_headers, new="é1" * 25).status_code == 422   # 75 bytes


def test_wrong_current_password_is_rate_limited(client, admin_headers):
    for _ in range(5):
        assert change_password(client, admin_headers, current="Wrong12345").status_code == 400
    blocked = change_password(client, admin_headers)
    assert blocked.status_code == 429 and blocked.headers["Retry-After"]


def test_first_login_change_still_works_without_notice(client, create_employee, login, outbox):
    employee = create_employee(temporary_password="Welcome123")
    headers = login(employee["account"]["email"], "Welcome123")
    response = client.post("/api/auth/change-password", headers=headers,      # old client: no confirm field
                           json={"current_password": "Welcome123", "new_password": "MyOwnPass1"})
    assert response.status_code == 200
    assert response.json()["user"]["must_change_password"] is False
    assert outbox == []


def test_admin_reset_of_employee_password_still_works(client, admin_headers, create_employee, employee_login):
    employee = create_employee()
    staff = employee_login(employee)
    response = client.post(f"/api/employees/{employee['id']}/reset-password", headers=admin_headers,
                           json={"temporary_password": "TempPass99"})
    assert response.status_code == 200, response.text
    assert client.get("/api/auth/me", headers=staff).status_code == 401      # signed out at once


# ================================================================ B. change sign-in email

def test_email_change_waits_for_verification(client, admin_headers, outbox, db):
    response = request_email(client, admin_headers)
    assert response.status_code == 202, response.text
    assert response.json()["new_email"] == NEW_EMAIL
    assert len(outbox) == 1 and outbox[0]["To"] == NEW_EMAIL
    # Nothing changed yet: old email still signs in, session still valid
    assert client.get("/api/auth/me", headers=admin_headers).json()["email"] == ADMIN
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 200
    assert sign_in(client, NEW_EMAIL, DEFAULT_PASSWORD).status_code == 401
    # Only the hash is stored
    token = token_from(outbox[0])
    stored = fresh(db).scalar(select(AccountToken))
    assert stored.token_hash == hashlib.sha256(token.encode()).hexdigest() and token not in stored.token_hash


def test_email_change_verified(client, admin_headers, outbox, db):
    admin_id = client.get("/api/auth/me", headers=admin_headers).json()["id"]
    request_email(client, admin_headers)
    response = verify_email(client, token_from(outbox[0]))
    assert response.status_code == 200, response.text
    assert response.json()["email"] == NEW_EMAIL

    assert client.get("/api/auth/me", headers=admin_headers).status_code == 401       # signed out
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 401
    signed_in = sign_in(client, NEW_EMAIL, DEFAULT_PASSWORD)
    assert signed_in.status_code == 200
    assert signed_in.json()["user"]["id"] == admin_id and signed_in.json()["user"]["role"] == "admin"
    assert fresh(db).scalar(select(func.count()).select_from(User)) == 1                # no new account
    notice = outbox[1]
    assert notice["To"] == ADMIN and "email was changed" in notice["Subject"]


def test_email_change_keeps_employee_work_email_in_step(client, admin_headers, create_employee, employee_login,
                                                        outbox, db):
    admin_employee = create_employee(role="admin", email="boss@example.com")
    headers = employee_login(admin_employee, new_password="BossPass123")
    assert request_email(client, headers, "chief@example.com", "BossPass123").status_code == 202
    assert verify_email(client, token_from(outbox[0])).status_code == 200
    profile = client.get(f"/api/employees/{admin_employee['id']}", headers=admin_headers).json()
    assert profile["email"] == "chief@example.com"
    assert profile["account"]["email"] == "chief@example.com"


@pytest.mark.parametrize("taken_by", ["user", "employee"])
def test_email_change_rejects_used_addresses(client, admin_headers, make_user, create_employee, outbox, taken_by):
    if taken_by == "user":
        make_user(NEW_EMAIL, UserRole.HR)
    else:
        create_employee(email=NEW_EMAIL, login_email="someone.else@example.com")
    response = request_email(client, admin_headers)
    assert response.status_code == 409
    assert "new_email" in response.json()["detail"]["fields"]
    assert outbox == []


def test_email_change_needs_correct_password_and_a_new_address(client, admin_headers, outbox):
    wrong = request_email(client, admin_headers, password="Wrong12345")
    assert wrong.status_code == 400 and "current_password" in wrong.json()["detail"]["fields"]
    same = request_email(client, admin_headers, new_email=" ADMIN@example.com ")
    assert same.status_code == 422 and "new_email" in same.json()["detail"]["fields"]
    assert request_email(client, admin_headers, new_email="not-an-email").status_code == 422
    assert outbox == []


def test_email_change_is_admin_only(client, hr_headers, create_employee, employee_login, outbox):
    staff = employee_login(create_employee())
    assert request_email(client, staff, password="MyOwnPass1").status_code == 403
    assert request_email(client, hr_headers).status_code == 403
    assert client.post("/api/auth/change-email/request", json={"new_email": NEW_EMAIL,
                                                               "current_password": "x"}).status_code == 401
    assert outbox == []


def test_expired_email_link_is_refused(client, admin_headers, outbox, db):
    request_email(client, admin_headers)
    expire_all_links(db)
    assert verify_email(client, token_from(outbox[0])).status_code == 400
    assert client.get("/api/auth/me", headers=admin_headers).json()["email"] == ADMIN


def test_email_link_works_once(client, admin_headers, outbox):
    request_email(client, admin_headers)
    token = token_from(outbox[0])
    assert verify_email(client, token).status_code == 200
    assert verify_email(client, token).status_code == 400


def test_password_change_cancels_pending_email_change(client, admin_headers, outbox):
    request_email(client, admin_headers)
    change_password(client, admin_headers)
    assert verify_email(client, token_from(outbox[0])).status_code == 400


def test_email_taken_before_verification(client, admin_headers, make_user, outbox):
    request_email(client, admin_headers)
    make_user(NEW_EMAIL, UserRole.HR)
    token = token_from(outbox[0])
    assert verify_email(client, token).status_code == 409
    assert verify_email(client, token).status_code == 400          # the link is used up
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 200


def test_email_change_needs_smtp(client, admin_headers):
    response = request_email(client, admin_headers)                 # SMTP_ENABLED=false (default)
    assert response.status_code == 503


def test_email_change_reports_smtp_failure(client, admin_headers, outbox, monkeypatch, db):
    def broken(message):
        raise smtplib.SMTPServerDisconnected("down")
    monkeypatch.setattr(email_service, "_deliver", broken)
    assert request_email(client, admin_headers).status_code == 503
    assert fresh(db).scalar(select(func.count()).select_from(AccountToken)) == 0   # no dead link left


# ================================================================ C. forgot / reset password

def test_forgot_password_sends_a_link_to_an_admin(client, admin_headers, outbox):
    response = forgot(client, "  Admin@Example.com ")
    assert response.status_code == 202
    assert response.json()["message"] == account_recovery.RESET_REQUESTED
    assert len(outbox) == 1 and outbox[0]["To"] == ADMIN
    html = outbox[0].get_body(("html",)).get_content()
    assert "/reset-password#token=" in html and "15 minutes" in html


@pytest.mark.parametrize("who", ["unknown", "inactive admin", "hr", "employee"])
def test_forgot_password_same_answer_and_no_email_for_others(client, make_user, create_employee, outbox, who):
    email = {"unknown": "nobody@example.com", "inactive admin": "old.admin@example.com",
             "hr": "hr@example.com", "employee": "staff@example.com"}[who]
    if who == "inactive admin":
        make_user(email, UserRole.ADMIN, is_active=False)
    elif who == "hr":
        make_user(email, UserRole.HR)
    elif who == "employee":
        create_employee(email=email)
    response = forgot(client, email)
    assert response.status_code == 202
    assert response.json()["message"] == account_recovery.RESET_REQUESTED
    assert outbox == []


def test_forgot_password_without_smtp_is_503_for_everyone(client, admin_headers):
    assert forgot(client, ADMIN).status_code == 503
    assert forgot(client, "nobody@example.com").status_code == 503
    assert forgot(client, ADMIN).json() == forgot(client, "nobody@example.com").json()


def test_reset_password_flow(client, admin_headers, outbox):
    forgot(client)
    response = reset(client, token_from(outbox[0]))
    assert response.status_code == 200, response.text
    assert client.get("/api/auth/me", headers=admin_headers).status_code == 401     # old session gone
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 401
    assert sign_in(client, ADMIN, NEW_PASSWORD).status_code == 200
    assert "password was changed" in outbox[1]["Subject"]


def test_reset_link_rules(client, admin_headers, outbox, db):
    forgot(client)
    token = token_from(outbox[0])
    assert reset(client, "not-a-real-token").status_code == 400
    assert reset(client, token, confirm="Other12345").status_code == 422       # link not used up by this
    assert reset(client, token, new="weak").status_code == 422
    assert reset(client, token).status_code == 200
    assert reset(client, token, new="Another123").status_code == 400            # used once already


def test_expired_reset_link_is_refused(client, admin_headers, outbox, db):
    forgot(client)
    expire_all_links(db)
    assert reset(client, token_from(outbox[0])).status_code == 400
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 200


def test_new_reset_request_cancels_the_older_link(client, admin_headers, outbox):
    forgot(client)
    forgot(client)
    first, second = token_from(outbox[0]), token_from(outbox[1])
    assert reset(client, first).status_code == 400
    assert reset(client, second).status_code == 200


def test_deactivated_admin_cannot_use_an_earlier_link(client, admin_headers, outbox, db):
    forgot(client)
    db.execute(update(User).values(is_active=False))
    db.commit()
    assert reset(client, token_from(outbox[0])).status_code == 400


def test_reset_link_cannot_be_used_twice_at_the_same_moment(client, admin_headers, outbox):
    forgot(client)
    token = token_from(outbox[0])
    barrier, results = threading.Barrier(2), []

    def use_link():
        with SessionLocal() as session:
            barrier.wait()
            results.append(account_recovery.consume(session, token, TokenPurpose.PASSWORD_RESET) is not None)
            session.commit()

    threads = [threading.Thread(target=use_link) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert sorted(results) == [False, True]


def test_smtp_failure_after_reset_request_is_quiet(client, admin_headers, outbox, monkeypatch):
    def broken(message):
        raise OSError("connection refused")
    monkeypatch.setattr(email_service, "_deliver", broken)
    assert forgot(client).status_code == 202


def test_tokens_and_links_never_reach_the_logs(client, admin_headers, outbox, caplog):
    caplog.set_level(logging.DEBUG)
    forgot(client)
    token = token_from(outbox[0])
    reset(client, token)
    assert token not in caplog.text and "#token=" not in caplog.text
    assert NEW_PASSWORD not in caplog.text


# ================================================================ D. rate limits

def test_failed_sign_ins_are_limited(client, make_user, monkeypatch):
    make_user(ADMIN)
    for _ in range(5):
        assert sign_in(client, ADMIN, "Wrong12345").status_code == 401
    blocked = sign_in(client, ADMIN, DEFAULT_PASSWORD)              # even the right password waits
    assert blocked.status_code == 429 and int(blocked.headers["Retry-After"]) > 0
    later = rate_limit._now() + timedelta(minutes=16)
    monkeypatch.setattr(rate_limit, "_now", lambda: later)
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 200


def test_successful_sign_in_resets_the_count(client, make_user):
    make_user(ADMIN)
    for _ in range(4):
        sign_in(client, ADMIN, "Wrong12345")
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 200
    for _ in range(4):
        assert sign_in(client, ADMIN, "Wrong12345").status_code == 401
    assert sign_in(client, ADMIN, DEFAULT_PASSWORD).status_code == 200


def test_forgot_password_limits(client, admin_headers, outbox):
    for _ in range(3):
        assert forgot(client).status_code == 202
    assert forgot(client).status_code == 202 and len(outbox) == 3       # 4th: same answer, no email
    assert forgot(client, "other@example.com").status_code == 202
    assert forgot(client, "other@example.com").status_code == 429        # 6th from this address


def test_invalid_links_are_limited(client, outbox):
    for _ in range(10):
        assert reset(client, "guess-" + "x" * 30).status_code == 400
    assert reset(client, "guess-" + "y" * 30).status_code == 429
    assert verify_email(client, "guess").status_code == 429


def test_rate_limits_store_no_emails_or_ips(client, make_user, db):
    make_user(ADMIN)
    sign_in(client, ADMIN, "Wrong12345")
    from app.models import RateLimitHit
    buckets = fresh(db).scalars(select(RateLimitHit.bucket)).all()
    assert buckets and all(re.fullmatch(r"[0-9a-f]{64}", b) for b in buckets)


# ================================================================ E. SMTP sending and settings

class FakeSMTP:
    instances = []

    def __init__(self, host, port, timeout=None, context=None):
        self.host, self.port, self.timeout, self.context = host, port, timeout, context
        self.calls = []
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.calls.append("quit")

    def starttls(self, context=None):
        assert context is not None and context.verify_mode.name == "CERT_REQUIRED"
        self.calls.append("starttls")

    def login(self, username, password):
        self.calls.append(("login", username))

    def send_message(self, message):
        self.calls.append(("send", message["To"]))


@pytest.fixture
def smtp_settings(monkeypatch):
    FakeSMTP.instances = []
    for name, value in {"smtp_enabled": True, "smtp_host": "smtp.example.com", "smtp_port": 587,
                        "smtp_username": "mailer", "smtp_from_email": "hrms@example.com"}.items():
        monkeypatch.setattr(settings, name, value)
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSMTP)


def test_smtp_uses_starttls_and_login(smtp_settings):
    email_service.send_email("to@example.com", "Hi", "text", "<p>html</p>", kind="test")
    server = FakeSMTP.instances[0]
    assert (server.host, server.port, server.timeout) == ("smtp.example.com", 587, 15)
    assert server.calls == ["starttls", ("login", "mailer"), ("send", "to@example.com"), "quit"]


def test_smtp_implicit_tls(smtp_settings, monkeypatch):
    monkeypatch.setattr(settings, "smtp_use_tls", False)
    monkeypatch.setattr(settings, "smtp_use_ssl", True)
    monkeypatch.setattr(settings, "smtp_port", 465)
    email_service.send_email("to@example.com", "Hi", "text", "<p>html</p>", kind="test")
    server = FakeSMTP.instances[0]
    assert server.context is not None and "starttls" not in server.calls


def test_smtp_errors_become_delivery_errors(smtp_settings, monkeypatch):
    def refuse(*args, **kwargs):
        raise smtplib.SMTPAuthenticationError(535, b"bad credentials")
    monkeypatch.setattr(FakeSMTP, "login", refuse)
    with pytest.raises(email_service.EmailDeliveryError):
        email_service.send_email("to@example.com", "Hi", "text", "<p>html</p>", kind="test")


def test_message_has_text_and_html_and_sender_name(smtp_settings):
    message = email_service.build_message("to@example.com", "Subject", "plain", "<p>rich</p>")
    assert message["From"] == "Dotsoft HRMS <hrms@example.com>"
    assert message.get_body(("plain",)).get_content().strip() == "plain"
    assert "<p>rich</p>" in message.get_body(("html",)).get_content()


BASE = {"database_url": "mysql+pymysql://u:p@localhost/hrms_db", "jwt_secret_key": "x" * 64}


@pytest.mark.parametrize("values", [
    {"smtp_enabled": True, "smtp_host": "", "smtp_from_email": "a@b.com"},
    {"smtp_enabled": True, "smtp_host": "h", "smtp_from_email": ""},
    {"smtp_enabled": True, "smtp_host": "h", "smtp_from_email": "a@b.com", "smtp_use_tls": True, "smtp_use_ssl": True},
    {"smtp_enabled": True, "smtp_host": "h", "smtp_from_email": "a@b.com", "smtp_username": "u"},   # no password
    {"frontend_url": "hrms.example.com"},
    {"environment": "production", "bcrypt_rounds": 12, "cors_origins": "https://hrms.example.com",
     "smtp_enabled": True, "smtp_host": "h", "smtp_from_email": "a@b.com", "frontend_url": "http://hrms.example.com"},
])
def test_bad_email_settings_stop_the_app(values):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **BASE, **values)


def test_good_email_settings():
    s = Settings(_env_file=None, **BASE, smtp_enabled=True, smtp_host="smtp.hostinger.com", smtp_port=465,
                 smtp_use_tls=False, smtp_use_ssl=True, smtp_username="hr@co.com", smtp_password="pw",
                 smtp_from_email="hr@co.com", frontend_url="https://hrms.co.com/")
    assert s.frontend_url == "https://hrms.co.com"
    assert "pw" not in repr(s)                                   # the password is hidden


# ================================================================ F. emergency recovery script

@pytest.fixture
def answers(monkeypatch):
    """answers(passwords=[...], confirm="YES", email=None) feeds the script's prompts."""
    def _set(passwords=(NEW_PASSWORD, NEW_PASSWORD), confirm="YES", email=None):
        secret = iter(passwords)
        monkeypatch.setattr(getpass, "getpass", lambda prompt="": next(secret))
        replies = iter([r for r in (email, confirm) if r is not None])
        monkeypatch.setattr(builtins, "input", lambda prompt="": next(replies))
    return _set


def test_emergency_reset(client, admin_headers, answers, capsys):
    answers(email="Admin@Example.com")
    reset_admin_password.main([])
    output = capsys.readouterr().out
    assert "Done." in output and NEW_PASSWORD not in output
    assert client.get("/api/auth/me", headers=admin_headers).status_code == 401
    assert sign_in(client, ADMIN, NEW_PASSWORD).status_code == 200


@pytest.mark.parametrize("problem", ["not admin", "unknown", "mismatch", "weak", "not confirmed"])
def test_emergency_reset_refuses_or_cancels(client, make_user, answers, problem):
    make_user(ADMIN)
    make_user("hr@example.com", UserRole.HR)
    email = {"not admin": "hr@example.com", "unknown": "ghost@example.com"}.get(problem, ADMIN)
    passwords = {"mismatch": (NEW_PASSWORD, "Other12345"), "weak": ("short", "short")}.get(
        problem, (NEW_PASSWORD, NEW_PASSWORD))
    answers(passwords=passwords, confirm="no" if problem == "not confirmed" else "YES")
    if problem == "not confirmed":
        reset_admin_password.main(["--email", email])
    else:
        with pytest.raises(SystemExit):
            reset_admin_password.main(["--email", email])
    assert sign_in(client, email, NEW_PASSWORD).status_code == 401          # nothing changed


def test_emergency_reset_can_reactivate(client, make_user, answers):
    make_user(ADMIN, is_active=False)
    answers()
    with pytest.raises(SystemExit):
        reset_admin_password.main(["--email", ADMIN])                        # needs --activate
    answers()
    reset_admin_password.main(["--email", ADMIN, "--activate"])
    assert sign_in(client, ADMIN, NEW_PASSWORD).status_code == 200


def test_emergency_reset_cancels_pending_links(client, admin_headers, outbox, answers):
    forgot(client)
    answers()
    reset_admin_password.main(["--email", ADMIN])
    assert reset(client, token_from(outbox[0]), new="Third12345").status_code == 400
