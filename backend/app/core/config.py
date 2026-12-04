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

    # --- CORS: frontend URLs allowed to call the API, comma-separated ---
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    @field_validator("jwt_secret_key")
    @classmethod
    def secret_must_be_strong(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters long")
        return value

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
