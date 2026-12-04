from app.core.security import hash_password, utc_now_seconds
from app.models import User


def set_password(user: User, plain_password: str, *, temporary: bool) -> None:
    """Store a new password hash. The caller commits.

    temporary=True  (set by admin/HR): the user must change it at next sign-in.
    Either way, tokens issued before now stop working.
    """
    user.password_hash = hash_password(plain_password)
    user.must_change_password = temporary
    user.password_changed_at = utc_now_seconds()
