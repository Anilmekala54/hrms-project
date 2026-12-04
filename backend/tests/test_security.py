"""Unit tests for password hashing and JWT helpers (no HTTP)."""

import time
from datetime import datetime, timedelta, timezone

from jose import jwt

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    token_issued_before,
    verify_password,
)


def test_password_is_hashed_with_bcrypt_and_verifies():
    hashed = hash_password("Secret123")
    assert hashed.startswith("$2b$")
    assert "Secret123" not in hashed
    assert verify_password("Secret123", hashed)
    assert not verify_password("secret123", hashed)


def test_same_password_gets_different_hashes():
    assert hash_password("Secret123") != hash_password("Secret123")  # random salt


def test_malformed_hash_is_a_failed_check_not_a_crash():
    assert verify_password("anything", "not-a-bcrypt-hash") is False


def test_token_round_trip():
    token, expires_in = create_access_token(42)
    user_id, issued_at = decode_access_token(token)
    assert user_id == 42
    assert expires_in == settings.access_token_expire_minutes * 60
    assert abs(issued_at - time.time()) < 5


def test_expired_token_is_rejected():
    payload = {"sub": "1", "type": "access", "iat": int(time.time()) - 100, "exp": int(time.time()) - 10}
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    assert decode_access_token(token) is None


def test_token_signed_with_another_secret_is_rejected():
    payload = {"sub": "1", "type": "access", "iat": int(time.time()), "exp": int(time.time()) + 60}
    token = jwt.encode(payload, "x" * 40, algorithm="HS256")
    assert decode_access_token(token) is None


def test_garbage_token_is_rejected():
    assert decode_access_token("abc.def.ghi") is None


def test_token_issued_before_password_change():
    now = datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)
    now_ts = int(now.replace(tzinfo=timezone.utc).timestamp())
    assert token_issued_before(now_ts - 5, now) is True
    assert token_issued_before(now_ts, now) is False  # same second counts as after
    assert token_issued_before(now_ts + 5, now - timedelta(seconds=1)) is False
    assert token_issued_before(now_ts, None) is False  # password never changed
