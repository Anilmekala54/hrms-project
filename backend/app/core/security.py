"""Password hashing and JWT helpers.

Passwords: hashed with bcrypt (salted, deliberately slow). We call the
`bcrypt` library directly; passlib 1.9 does not work reliably with bcrypt 5.

Tokens: signed JWTs. The payload only holds the user id ("sub") and
expiry. The role is always re-read from the database on each request,
so changing or deactivating a user takes effect immediately.
"""

from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings

# bcrypt only looks at the first 72 bytes of a password. Longer passwords
# are rejected by the schemas so nobody is silently truncated.
MAX_PASSWORD_BYTES = 72


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except ValueError:
        # Malformed hash or over-long password: treat as a failed login.
        return False


# A real bcrypt hash used when the email does not exist, so a failed login
# takes the same time either way and cannot reveal which emails are registered.
DUMMY_PASSWORD_HASH = hash_password("dummy-password-for-timing")


def create_access_token(user_id: int) -> tuple[str, int]:
    """Return (token, lifetime_in_seconds)."""
    expires_in = settings.access_token_expire_minutes * 60
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "type": "access",
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_in


def decode_access_token(token: str) -> tuple[int, int] | None:
    """Return (user_id, issued_at_unix_seconds) for a valid token, or None."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
    except JWTError:
        return None

    if payload.get("type") != "access":
        return None
    try:
        return int(payload["sub"]), int(payload["iat"])
    except (KeyError, TypeError, ValueError):
        return None


def utc_now_seconds() -> datetime:
    """Current UTC time without microseconds (MySQL DATETIME would round them,
    which could make a brand-new token look older than the password change)."""
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


def token_issued_before(issued_at: int, moment: datetime | None) -> bool:
    """True if a token issued at `issued_at` predates `moment` (naive UTC)."""
    if moment is None:
        return False
    return issued_at < int(moment.replace(tzinfo=timezone.utc).timestamp())
