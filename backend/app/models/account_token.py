"""One-time links sent by email: password reset and new-email verification.

Only the SHA-256 hash of each token is stored. The token itself exists only in
the email, so a database leak cannot be used to reset passwords.
"""

import enum
from datetime import datetime

from sqlalchemy import BigInteger, CHAR, DateTime, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import enum_values


class TokenPurpose(str, enum.Enum):
    PASSWORD_RESET = "password_reset"
    EMAIL_CHANGE = "email_change"


class AccountToken(Base):
    __tablename__ = "account_tokens"
    __table_args__ = (Index("ix_account_tokens_user_purpose", "user_id", "purpose"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    purpose: Mapped[TokenPurpose] = mapped_column(
        Enum(TokenPurpose, name="token_purpose", values_callable=enum_values), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(CHAR(64), unique=True, nullable=False)
    new_email: Mapped[str | None] = mapped_column(String(255), nullable=True)   # email change only
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)       # UTC
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class RateLimitHit(Base):
    """One counted attempt (failed sign-in, reset request...). Kept in MySQL so the
    limit is shared by all API workers. `bucket` is a SHA-256 of rule + email/IP,
    so no email address or IP is stored in plain text. Rows older than a day are purged."""

    __tablename__ = "rate_limit_hits"
    __table_args__ = (Index("ix_rate_limit_hits_bucket_created", "bucket", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    bucket: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
