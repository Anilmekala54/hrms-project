"""Forgot password, reset password, and changing the sign-in email.

Self-service recovery is for active Admin accounts only. HR and employees
keep the existing flow: Admin/HR sets a temporary password for them.

Links:  {FRONTEND_URL}/reset-password#token=...   and   /verify-email#token=...
The token is after "#", so browsers never send it to any server (not in
web-server logs, not in the Referer header). Only its SHA-256 is stored.
"""

import logging
from datetime import timedelta

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_link_token, new_link_token, utc_now_seconds, verify_password
from app.models import AccountToken, Employee, TokenPurpose, User
from app.models.enums import UserRole
from app.services import email_service, email_templates, rate_limit
from app.services.account_service import revoke_sessions, set_password
from app.services.employee_service import field_error

log = logging.getLogger("app.security")

RESET_REQUESTED = ("If an eligible account exists for this email address, "
                   "password reset instructions will be sent.")
INVALID_LINK = "This link is invalid, has expired or was already used. Please request a new one."
RECOVERY_UNAVAILABLE = ("Password recovery by email is not available on this server yet. "
                        "Please contact your system administrator.")
EMAIL_UNAVAILABLE = ("Email is not set up on this server, so a new address can't be verified. "
                     "Please ask your system administrator to configure SMTP.")
EMAIL_TAKEN = "Another account already uses this email address."
MAX_TOKEN_LENGTH = 128


def link(path: str, token: str) -> str:
    return f"{settings.frontend_url}/{path}#token={token}"


def is_eligible(user: User | None) -> bool:
    """Who may use self-service recovery and email change."""
    return user is not None and user.is_active and user.role == UserRole.ADMIN


# ---------------------------------------------------------------- tokens

def purge_expired_tokens(db: Session) -> None:
    """Delete links that expired more than a day ago (used or not). Called on each new request."""
    db.execute(delete(AccountToken).where(AccountToken.expires_at < utc_now_seconds() - timedelta(days=1)))


def _issue(db: Session, user: User, purpose: TokenPurpose, minutes: int, new_email: str | None = None) -> str:
    """Create a new link and cancel the user's older pending one of the same kind. The caller commits."""
    db.execute(delete(AccountToken).where(
        AccountToken.user_id == user.id, AccountToken.purpose == purpose, AccountToken.used_at.is_(None)))
    token, digest = new_link_token()
    now = utc_now_seconds()
    db.add(AccountToken(user_id=user.id, purpose=purpose, token_hash=digest, new_email=new_email,
                        created_at=now, expires_at=now + timedelta(minutes=minutes)))
    return token


def consume(db: Session, token: str, purpose: TokenPurpose) -> AccountToken | None:
    """Mark a valid, unused, unexpired link as used, or return None.

    One UPDATE ... WHERE used_at IS NULL does the check and the marking together.
    If two requests use the same link at once, MySQL lets only one of them change
    the row; the other sees 0 rows. The caller commits (with the password change,
    so both happen or neither does).
    """
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return None
    digest = hash_link_token(token)
    now = utc_now_seconds()
    result = db.execute(
        update(AccountToken)
        .where(AccountToken.token_hash == digest, AccountToken.purpose == purpose,
               AccountToken.used_at.is_(None), AccountToken.expires_at > now)
        .values(used_at=now)
    )
    if result.rowcount != 1:
        return None
    return db.scalar(select(AccountToken).where(AccountToken.token_hash == digest))


def _invalid_link(db: Session, ip: str) -> HTTPException:
    db.rollback()
    rate_limit.record(db, rate_limit.LINK_IP, ip)
    return HTTPException(status.HTTP_400_BAD_REQUEST, INVALID_LINK)


# ---------------------------------------------------------------- forgot / reset password

def request_password_reset(db: Session, email: str, ip: str, background: BackgroundTasks) -> None:
    """Always the same answer, whether or not the email belongs to an eligible account."""
    rate_limit.enforce(db, rate_limit.FORGOT_IP, ip, "Too many reset requests from this network.")
    if not email_service.is_enabled():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, RECOVERY_UNAVAILABLE)
    rate_limit.record(db, rate_limit.FORGOT_IP, ip)

    # Counted for every address, known or not, so both take the same path.
    if rate_limit.retry_after(db, rate_limit.FORGOT_EMAIL, email):
        log.warning("password reset: per-email limit reached, no email sent")
        return
    rate_limit.record(db, rate_limit.FORGOT_EMAIL, email)

    user = db.scalar(select(User).where(User.email == email))
    if not is_eligible(user):
        log.info("password reset requested for an unknown or ineligible address")
        return

    purge_expired_tokens(db)
    minutes = settings.password_reset_expire_minutes
    token = _issue(db, user, TokenPurpose.PASSWORD_RESET, minutes)
    db.commit()
    log.info("password reset link issued user_id=%s", user.id)
    subject, text, html = email_templates.password_reset(link("reset-password", token), minutes)
    # Sent after the response, in a worker thread: the answer time does not
    # reveal whether an email was sent, and SMTP never blocks the event loop.
    background.add_task(email_service.send_quietly, user.email, subject, text, html, kind="password_reset")


def reset_password(db: Session, token: str, new_password: str, ip: str, background: BackgroundTasks) -> None:
    rate_limit.enforce(db, rate_limit.LINK_IP, ip, "Too many attempts with invalid links.")
    record = consume(db, token, TokenPurpose.PASSWORD_RESET)
    user = db.get(User, record.user_id) if record else None
    if not is_eligible(user):
        raise _invalid_link(db, ip)

    set_password(user, new_password, temporary=False)   # also signs out all sessions, cancels other links
    db.commit()
    log.info("password reset completed user_id=%s", user.id)
    subject, text, html = email_templates.password_changed()
    background.add_task(email_service.send_quietly, user.email, subject, text, html, kind="password_changed")


# ---------------------------------------------------------------- change sign-in email

def _check_email_free(db: Session, user: User, email: str) -> None:
    other_user = db.scalar(select(User.id).where(User.email == email, User.id != user.id))
    own_employee_id = user.employee.id if user.employee else None
    other_employee = db.scalar(select(Employee.id).where(
        Employee.email == email, Employee.id != (own_employee_id or 0)))   # MySQL compares case-insensitively
    if other_user or other_employee:
        raise field_error(409, "This email address can't be used", {"new_email": EMAIL_TAKEN})


def request_email_change(db: Session, user: User, new_email: str, current_password: str) -> int:
    """Send a confirmation link to the new address. Nothing changes until it is opened.
    Returns the link lifetime in minutes."""
    key = str(user.id)
    rate_limit.enforce(db, rate_limit.CURRENT_PASSWORD, key, "Too many wrong passwords.")
    rate_limit.enforce(db, rate_limit.EMAIL_CHANGE, key, "Too many email change requests.")
    if not email_service.is_enabled():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, EMAIL_UNAVAILABLE)
    if not verify_password(current_password, user.password_hash):
        rate_limit.record(db, rate_limit.CURRENT_PASSWORD, key)
        raise field_error(400, "Fix 1 field to continue",
                          {"current_password": "Your current password is incorrect."})
    if new_email == user.email:
        raise field_error(422, "Fix 1 field to continue", {"new_email": "This is already your sign-in email."})
    _check_email_free(db, user, new_email)

    rate_limit.record(db, rate_limit.EMAIL_CHANGE, key)
    purge_expired_tokens(db)
    minutes = settings.email_verification_expire_minutes
    token = _issue(db, user, TokenPurpose.EMAIL_CHANGE, minutes, new_email)
    db.commit()

    subject, text, html = email_templates.verify_new_email(link("verify-email", token), new_email, minutes)
    try:
        email_service.send_email(new_email, subject, text, html, kind="email_verification")
    except email_service.EmailDeliveryError:
        db.execute(delete(AccountToken).where(AccountToken.token_hash == hash_link_token(token)))
        db.commit()
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "We couldn't send the confirmation email. Check the address and try again later.") from None
    log.info("email change requested user_id=%s", user.id)
    return minutes


def confirm_email_change(db: Session, token: str, ip: str, background: BackgroundTasks) -> str:
    """Apply the new email, sign out every session and tell the old address. Returns the new email."""
    rate_limit.enforce(db, rate_limit.LINK_IP, ip, "Too many attempts with invalid links.")
    record = consume(db, token, TokenPurpose.EMAIL_CHANGE)
    user = db.get(User, record.user_id) if record else None
    if not is_eligible(user) or not record.new_email:
        raise _invalid_link(db, ip)

    new_email, old_email = record.new_email, user.email
    try:
        _check_email_free(db, user, new_email)        # someone may have taken it meanwhile
    except HTTPException:
        db.commit()                                   # the link stays used
        raise

    # Keep the employee profile's work email in step if it was the same address.
    if user.employee and user.employee.email.lower() == old_email.lower():
        user.employee.email = new_email
    user.email = new_email
    revoke_sessions(user)
    try:
        db.commit()
    except IntegrityError:                            # taken by a parallel request
        db.rollback()
        raise field_error(409, "This email address can't be used", {"new_email": EMAIL_TAKEN}) from None

    log.info("email change completed user_id=%s", user.id)
    subject, text, html = email_templates.email_changed(new_email)
    background.add_task(email_service.send_quietly, old_email, subject, text, html, kind="email_changed")
    return new_email
