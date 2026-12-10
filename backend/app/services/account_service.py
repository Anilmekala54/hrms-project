from sqlalchemy import delete
from sqlalchemy.orm import object_session

from app.core.security import hash_password, utc_now_seconds
from app.models import AccountToken, User


def revoke_sessions(user: User) -> None:
    """Sign the user out everywhere and cancel their pending email links
    (password reset, email change). The caller commits.

    token_version is raised in SQL (token_version + 1), so two changes at the
    same moment cannot both write the same number. Read it again after commit.
    """
    if user.id is None:          # brand-new account: nothing to revoke yet
        return
    user.token_version = User.token_version + 1
    session = object_session(user)
    if session is not None:
        session.execute(delete(AccountToken).where(
            AccountToken.user_id == user.id, AccountToken.used_at.is_(None)))


def set_password(user: User, plain_password: str, *, temporary: bool) -> None:
    """Store a new password hash. The caller commits.

    temporary=True  (set by admin/HR): the user must change it at next sign-in.
    Either way, every existing session and pending email link stops working.
    """
    user.password_hash = hash_password(plain_password)
    user.must_change_password = temporary
    user.password_changed_at = utc_now_seconds()
    revoke_sessions(user)
