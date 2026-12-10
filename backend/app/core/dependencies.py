"""Reusable FastAPI dependencies for authentication and authorization.

Usage in a route:

    @router.get("/something")
    def handler(user: User = Depends(get_current_user)): ...          # any logged-in user

    @router.get("/admin-thing", dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.HR))])
    def handler(): ...                                                 # admin or HR only
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import read_access_token, token_issued_before
from app.database import get_db
from app.models import User
from app.models.enums import UserRole

# auto_error=False lets us return our own consistent 401 message.
bearer_scheme = HTTPBearer(auto_error=False)

# Roles that can manage employees. HR has the same access as Admin for now.
STAFF_ROLES = (UserRole.ADMIN, UserRole.HR)

PASSWORD_CHANGE_REQUIRED = "password_change_required"


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """A valid, active user, even one who still has to change a temporary password.
    Only /auth/me and /auth/change-password use this directly."""
    if credentials is None:
        raise _unauthorized("Not authenticated")

    claims = read_access_token(credentials.credentials)
    if claims is None:
        raise _unauthorized("Invalid or expired token")
    user_id, issued_at, version = claims

    # Always load the user fresh, so role changes and deactivation apply at once.
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise _unauthorized("Invalid or expired token")

    # A password change/reset signs out every token issued before it.
    # A password or email change signs out every token issued before it. The version
    # check also catches tokens issued in the same second as the change.
    if version != user.token_version or token_issued_before(issued_at, user.password_changed_at):
        raise _unauthorized("Your sign-in details were changed. Please sign in again.")
    return user


def get_current_user(user: User = Depends(get_authenticated_user)) -> User:
    """A signed-in user who is allowed to use the app (no pending password change)."""
    if user.must_change_password:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "message": "Please change your temporary password to continue",
                "code": PASSWORD_CHANGE_REQUIRED,
            },
        )
    return user


def require_roles(*allowed_roles: UserRole):
    """Dependency factory: allow only users whose role is in allowed_roles."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return user

    return checker


# Ready-made shortcut for admin/HR-only routes.
require_staff = require_roles(*STAFF_ROLES)
