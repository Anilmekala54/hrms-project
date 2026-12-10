"""Rate limits for sign-in and account recovery.

Attempts are counted in the rate_limit_hits table, so the limits hold across
all API workers and restarts. Only a SHA-256 of "rule | email-or-IP" is stored.

Behind Nginx the client IP is correct only if uvicorn runs with
--proxy-headers --forwarded-allow-ips 127.0.0.1 (see deploy/systemd).
"""

import hashlib
import logging
import random
from datetime import datetime, timedelta, timezone
from typing import NamedTuple

from fastapi import HTTPException, Request, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import RateLimitHit

log = logging.getLogger("app.security")


class Rule(NamedTuple):
    name: str
    limit: int          # attempts allowed ...
    window: int         # ... per this many seconds


# Failed sign-ins: per email from one address, and per address overall
LOGIN_EMAIL_IP = Rule("login:email+ip", 5, 15 * 60)
LOGIN_IP = Rule("login:ip", 30, 15 * 60)
# Wrong current password on change password / change email (per signed-in user)
CURRENT_PASSWORD = Rule("current-password:user", 5, 15 * 60)
# "Forgot password" requests
FORGOT_IP = Rule("forgot:ip", 5, 15 * 60)
FORGOT_EMAIL = Rule("forgot:email", 3, 60 * 60)      # over this: no more emails, same answer
# Invalid / expired / reused links (reset password, verify email)
LINK_IP = Rule("link:ip", 10, 15 * 60)
# Email change requests (each sends an email)
EMAIL_CHANGE = Rule("email-change:user", 5, 60 * 60)

KEEP_FOR = timedelta(days=1)    # longer than any window


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _bucket(rule: Rule, key: str) -> str:
    return hashlib.sha256(f"{rule.name}|{key.strip().lower()}".encode("utf-8")).hexdigest()


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def retry_after(db: Session, rule: Rule, key: str) -> int:
    """0 if another attempt is allowed, else the seconds to wait."""
    if not settings.rate_limit_enabled:
        return 0
    since = _now() - timedelta(seconds=rule.window)
    count, oldest = db.execute(
        select(func.count(), func.min(RateLimitHit.created_at))
        .where(RateLimitHit.bucket == _bucket(rule, key), RateLimitHit.created_at > since)
    ).one()
    if count < rule.limit:
        return 0
    return max(1, int((oldest - since).total_seconds()) + 1)


def enforce(db: Session, rule: Rule, key: str, message: str) -> None:
    """Raise 429 (with Retry-After) if the limit is reached."""
    wait = retry_after(db, rule, key)
    if wait:
        log.warning("rate limit reached: %s", rule.name)
        minutes = max(1, round(wait / 60))
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"{message} Try again in {minutes} minute{'s' if minutes != 1 else ''}.",
            headers={"Retry-After": str(wait)},
        )


def record(db: Session, rule: Rule, key: str) -> None:
    """Count one attempt. Commits on its own, so call it before raising an error."""
    if not settings.rate_limit_enabled:
        return
    db.add(RateLimitHit(bucket=_bucket(rule, key), created_at=_now()))
    if random.random() < 0.05:      # now and then, drop rows nobody needs any more
        purge_old(db)
    db.commit()


def clear(db: Session, rule: Rule, key: str) -> None:
    """Forget the counted attempts (e.g. after a successful sign-in). The caller commits."""
    db.execute(delete(RateLimitHit).where(RateLimitHit.bucket == _bucket(rule, key)))


def purge_old(db: Session) -> None:
    db.execute(delete(RateLimitHit).where(RateLimitHit.created_at < _now() - KEEP_FOR))
