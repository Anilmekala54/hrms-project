"""All configuration comes from environment variables (or backend/.env).

Nothing secret is hard-coded here. A missing required value stops the app
at startup with a clear error instead of failing later at runtime.
"""

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/.env, found by path so it works no matter which folder you run from
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")  # Python's weekday() order


class Settings(BaseSettings):
    # --- Environment ---
    # "production" turns on stricter checks and hides the API docs by default.
    environment: Literal["development", "production"] = "development"
    # Swagger UI at /docs. Default: on in development, off in production.
    enable_api_docs: bool | None = None

    # --- Database ---
    database_url: str
    sql_echo: bool = False  # set SQL_ECHO=true in .env to print every query

    # --- JWT authentication ---
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # bcrypt work factor. 12 is a sensible production value; the test suite
    # lowers it to 4 so hundreds of test passwords hash quickly.
    bcrypt_rounds: int = Field(default=12, ge=4, le=15)

    # --- Attendance rules ---
    attendance_timezone: str = "Asia/Kolkata"   # decides what "today" is
    work_day_start: str = "09:00"               # HH:MM, local time
    work_day_end: str = "18:00"
    late_grace_minutes: int = Field(default=15, ge=0, le=240)   # late if checked in after start + grace
    min_work_hours: float = Field(default=8, gt=0, le=24)       # less = early departure (breaks not counted)
    weekly_off_days: str = "sat,sun"            # comma-separated: mon,tue,wed,thu,fri,sat,sun

    # --- CORS: frontend URLs allowed to call the API, comma-separated ---
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    @field_validator("jwt_secret_key")
    @classmethod
    def secret_must_be_strong(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters long")
        return value

    @field_validator("work_day_start", "work_day_end")
    @classmethod
    def check_time_of_day(cls, value: str) -> str:
        hours, _, minutes = value.partition(":")
        if not (hours.isdigit() and minutes.isdigit() and int(hours) < 24 and int(minutes) < 60):
            raise ValueError("Use 24-hour HH:MM, e.g. 09:00")
        return f"{int(hours):02d}:{int(minutes):02d}"

    @field_validator("weekly_off_days")
    @classmethod
    def check_off_days(cls, value: str) -> str:
        days = [d.strip().lower()[:3] for d in value.split(",") if d.strip()]
        unknown = set(days) - set(WEEKDAYS)
        if unknown:
            raise ValueError(f"Unknown day(s): {', '.join(sorted(unknown))}. Use mon,tue,wed,thu,fri,sat,sun")
        return ",".join(days)

    @field_validator("attendance_timezone")
    @classmethod
    def check_timezone(cls, value: str) -> str:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError(f"Unknown time zone {value!r}, e.g. Asia/Kolkata") from None
        return value

    @model_validator(mode="after")
    def work_day_order(self):
        if self.work_day_end <= self.work_day_start:
            raise ValueError("WORK_DAY_END must be later than WORK_DAY_START")
        return self

    @model_validator(mode="after")
    def production_safety_checks(self):
        """Refuse to start in production with development-only settings."""
        if self.environment == "production":
            if self.bcrypt_rounds < 12:
                raise ValueError("BCRYPT_ROUNDS must be at least 12 in production")
            if any("localhost" in o or "127.0.0.1" in o for o in self.cors_origin_list):
                raise ValueError("CORS_ORIGINS must list your real domain (no localhost) in production")
            if self.sql_echo:
                raise ValueError("SQL_ECHO must be false in production (it would log personal data)")
        return self

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def docs_enabled(self) -> bool:
        return self.enable_api_docs if self.enable_api_docs is not None else not self.is_production

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
