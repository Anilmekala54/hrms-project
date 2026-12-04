import re
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """A page of results plus the numbers needed to draw pagination."""

    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72  # bcrypt only uses the first 72 bytes


def check_password_rules(value: str) -> str:
    """One set of password rules for temporary, reset and self-chosen passwords."""
    if len(value) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Use at least {MIN_PASSWORD_LENGTH} characters")
    if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_BYTES} bytes")
    if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
        raise ValueError("Password must contain at least one letter and one number")
    return value


PHONE_PATTERN = re.compile(r"^\+?[0-9 ()-]+$")


def check_phone(value: str | None) -> str | None:
    if value is None:
        return None
    digits = sum(ch.isdigit() for ch in value)
    if not PHONE_PATTERN.match(value) or not 7 <= digits <= 15:
        raise ValueError("Enter a valid phone number, like +91 98765 43210")
    return value


def strip_text(value):
    """Trim surrounding spaces; turn empty strings into None for optional fields."""
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value
