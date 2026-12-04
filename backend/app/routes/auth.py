from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_authenticated_user
from app.core.security import DUMMY_PASSWORD_HASH, create_access_token, verify_password
from app.database import get_db
from app.models import User
from app.schemas.auth import (
    ChangePasswordRequest,
    CurrentUserResponse,
    LoginRequest,
    TokenResponse,
)
from app.services.account_service import set_password
from app.services.employee_service import field_error

router = APIRouter(prefix="/auth", tags=["Authentication"])

# One message for "no such email" and "wrong password", so the login form
# cannot be used to find out which emails have accounts.
INVALID_CREDENTIALS = "Invalid email or password"


def _token_response(user: User) -> TokenResponse:
    token, expires_in = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=CurrentUserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email))

    if user is None:
        verify_password(data.password, DUMMY_PASSWORD_HASH)  # equalize timing
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, INVALID_CREDENTIALS)

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, INVALID_CREDENTIALS)

    if not user.is_active:
        # Only revealed after a correct password, so it leaks nothing.
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been deactivated")

    user.last_login_at = datetime.now()
    db.commit()
    db.refresh(user)
    # If must_change_password is true, the frontend sends the user to
    # "change password", and every other API refuses until they do.
    return _token_response(user)


@router.get("/me", response_model=CurrentUserResponse)
def me(current_user: User = Depends(get_authenticated_user)):
    return current_user


@router.post("/change-password", response_model=TokenResponse)
def change_password(
    data: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_authenticated_user),
):
    """Change your own password. Signs out your other sessions and returns a
    fresh token for this one."""
    if not verify_password(data.current_password, current_user.password_hash):
        raise field_error(400, "Fix 1 field to continue",
                          {"current_password": "Your current password is incorrect."})
    if verify_password(data.new_password, current_user.password_hash):
        raise field_error(422, "Fix 1 field to continue",
                          {"new_password": "Choose a password different from your current one."})

    set_password(current_user, data.new_password, temporary=False)
    db.commit()
    db.refresh(current_user)
    return _token_response(current_user)
