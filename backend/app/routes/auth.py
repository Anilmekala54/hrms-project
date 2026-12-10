from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_authenticated_user, require_roles
from app.core.security import DUMMY_PASSWORD_HASH, create_access_token, verify_password
from app.database import get_db
from app.models import User
from app.models.enums import UserRole
from app.schemas.auth import (
    ChangePasswordRequest,
    CurrentUserResponse,
    EmailChangeConfirmed,
    EmailChangeRequest,
    EmailChangeRequested,
    ForgotPasswordRequest,
    LinkTokenRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    TokenResponse,
)
from app.services import account_recovery, email_service, email_templates, rate_limit
from app.services.account_service import set_password
from app.services.employee_service import field_error

router = APIRouter(prefix="/auth", tags=["Authentication"])

# One message for "no such email" and "wrong password", so the login form
# cannot be used to find out which emails have accounts.
INVALID_CREDENTIALS = "Invalid email or password"
TOO_MANY_SIGN_INS = "Too many failed sign-in attempts."


def _token_response(user: User) -> TokenResponse:
    token, expires_in = create_access_token(user.id, user.token_version)
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=CurrentUserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = rate_limit.client_ip(request)
    email_key = f"{data.email}|{ip}"
    rate_limit.enforce(db, rate_limit.LOGIN_EMAIL_IP, email_key, TOO_MANY_SIGN_INS)
    rate_limit.enforce(db, rate_limit.LOGIN_IP, ip, TOO_MANY_SIGN_INS)

    user = db.scalar(select(User).where(User.email == data.email))
    if user is None:
        verify_password(data.password, DUMMY_PASSWORD_HASH)  # equalize timing
    if user is None or not verify_password(data.password, user.password_hash):
        rate_limit.record(db, rate_limit.LOGIN_EMAIL_IP, email_key)
        rate_limit.record(db, rate_limit.LOGIN_IP, ip)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, INVALID_CREDENTIALS)

    if not user.is_active:
        # Only revealed after a correct password, so it leaks nothing.
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been deactivated")

    rate_limit.clear(db, rate_limit.LOGIN_EMAIL_IP, email_key)
    user.last_login_at = datetime.now()
    db.commit()
    db.refresh(user)
    # If must_change_password is true, the frontend sends the user to
    # "change password", and every other API refuses until they do.
    return _token_response(user)


@router.get("/me",response_model=CurrentUserResponse)
def me(current_user: User = Depends(get_authenticated_user)):
    return current_user


@router.post("/change-password", response_model=TokenResponse)
def change_password(
    data: ChangePasswordRequest,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_authenticated_user),
):
    """Change your own password (every role, including the forced first-login change).
    Signs out all sessions, cancels pending email links and returns a fresh token.
    The Account Security page signs out this session too and asks for a new sign-in."""
    key = str(current_user.id)
    rate_limit.enforce(db, rate_limit.CURRENT_PASSWORD, key, "Too many wrong passwords.")
    if not verify_password(data.current_password, current_user.password_hash):
        rate_limit.record(db, rate_limit.CURRENT_PASSWORD, key)
        raise field_error(400, "Fix 1 field to continue",
                          {"current_password": "Your current password is incorrect."})
    if data.confirm_new_password is not None and data.confirm_new_password != data.new_password:
        raise field_error(422, "Fix 1 field to continue",
                          {"confirm_new_password": "Passwords do not match."})
    if verify_password(data.new_password, current_user.password_hash):
        raise field_error(422, "Fix 1 field to continue",
                          {"new_password": "Choose a password different from your current one."})

    was_temporary = current_user.must_change_password
    set_password(current_user, data.new_password, temporary=False)
    rate_limit.clear(db, rate_limit.CURRENT_PASSWORD, key)
    db.commit()
    db.refresh(current_user)
    if not was_temporary:   # no notice for the first-login change of a temporary password
        subject, text, html = email_templates.password_changed()
        background.add_task(email_service.send_quietly, current_user.email, subject, text, html,
                            kind="password_changed")
    return _token_response(current_user)


# ---------------------------------------------------------------- forgot / reset password (no sign-in)

@router.post("/forgot-password", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def forgot_password(data: ForgotPasswordRequest, request: Request, background: BackgroundTasks,
                    db: Session = Depends(get_db)):
    """Email a single-use reset link (15 minutes) to an active **Admin** account.
    The answer is the same whether or not such an account exists.
    HR and employees: Admin/HR resets their password from the employee page."""
    account_recovery.request_password_reset(db, data.email, rate_limit.client_ip(request), background)
    return MessageResponse(message=account_recovery.RESET_REQUESTED)


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(data: ResetPasswordRequest, request: Request, background: BackgroundTasks,
                   db: Session = Depends(get_db)):
    """Set a new password with the link from the email. Signs out every session."""
    if data.confirm_new_password != data.new_password:
        raise field_error(422, "Fix 1 field to continue", {"confirm_new_password": "Passwords do not match."})
    account_recovery.reset_password(db, data.token, data.new_password, rate_limit.client_ip(request), background)
    return MessageResponse(message="Your password has been reset. Sign in with your new password.")


# ---------------------------------------------------------------- change sign-in email (Admin)

@router.post("/change-email/request", response_model=EmailChangeRequested, status_code=status.HTTP_202_ACCEPTED)
def request_email_change(
    data: EmailChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Send a confirmation link to the new address (Admin only).
    The sign-in email stays the same until the link is opened."""
    minutes = account_recovery.request_email_change(db, current_user, data.new_email, data.current_password)
    return EmailChangeRequested(
        message=(f"We sent a confirmation link to {data.new_email}. It expires in {minutes} minutes. "
                 "Your sign-in email stays the same until you confirm."),
        new_email=data.new_email,
        expires_in_minutes=minutes,
    )


@router.post("/change-email/verify", response_model=EmailChangeConfirmed)
def verify_email_change(data: LinkTokenRequest, request: Request, background: BackgroundTasks,
                        db: Session = Depends(get_db)):
    """Confirm the new email with the link (no sign-in needed). Signs out every session."""
    email = account_recovery.confirm_email_change(db, data.token, rate_limit.client_ip(request), background)
    return EmailChangeConfirmed(message=f"Your sign-in email is now {email}. Please sign in again.", email=email)
