"""Password hashing and JWT helpers.

Passwords: hashed with bcrypt (salted, deliberately slow). We call the
`bcrypt` library directly; passlib 1.9 does not work reliably with bcrypt 5.

Tokens: signed JWTs. The payload only holds the user id ("sub") and
expiry. The role is always re-read from the database on each request,
so changing or deactivating a user takes effect immediately.
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import NamedTuple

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


def create_access_token(user_id: int, version: int = 0) -> tuple[str, int]:
    """Return (token, lifetime_in_seconds). `version` is the user's token_version."""
    expires_in = settings.access_token_expire_minutes * 60
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "type": "access",
        "ver": version,
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_in


class AccessClaims(NamedTuple):
    user_id: int
    issued_at: int   # unix seconds
    version: int     # the user's token_version when it was issued (0 for older tokens)


def decode_access_token(token: str) -> tuple[int, int] | None:
    """Return (user_id, issued_at_unix_seconds) for a valid token, or None."""
    claims = read_access_token(token)
    return (claims.user_id, claims.issued_at) if claims else None


def read_access_token(token: str) -> AccessClaims | None:
    """All checked claims of a valid access token, or None."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={
                "require_exp": True,
                "require_sub": True,
                "require_iat": True,
            },
        )
    except JWTError:
        return None

    if payload.get("type") != "access":
        return None

    try:
        return AccessClaims(int(payload["sub"]), int(payload["iat"]), int(payload.get("ver", 0)))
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


# ---------------------------------------------------------------- one-time email links

def new_link_token() -> tuple[str, str]:
    """A random single-use token for an email link -> (token, sha256_hex).
    Only the hash is stored; the token itself goes into the email."""
    token = secrets.token_urlsafe(32)   # 256 bits from the OS's secure random source
    return token, hash_link_token(token)


def hash_link_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
