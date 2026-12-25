"""Typed configuration. Production must supply secrets through its runtime."""
from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qs, urlparse

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


EVENT_CODES = ("hackathon", "startup", "job_fair", "job_fair_recruiter")
EVENT_NAMES = {
    "hackathon": "Hackathon",
    "startup": "Startup Conclave",
    "job_fair": "Job Fair Candidate",
    "job_fair_recruiter": "Job Fair Recruiter",
}
PREFIXES = {"hackathon": "HK", "startup": "ST", "job_fair": "JF",
            "job_fair_recruiter": "JR"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    environment: Literal["development", "test", "production"] = "development"
    database_url: str
    receipt_secret: str = Field(min_length=32)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    open_events: str = ""
    allow_simple_registrations: bool = False
    event_year: int = Field(default=2027, ge=2020, le=2100)
    hackathon_min_team_size: int = Field(default=2, ge=1, le=10)
    hackathon_max_team_size: int = Field(default=4, ge=1, le=10)
    startup_min_team_size: int = Field(default=1, ge=1, le=10)
    startup_max_team_size: int = Field(default=4, ge=1, le=10)

    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=5, ge=0, le=50)
    session_hours: int = Field(default=4, ge=1, le=12)
    registration_rate_limit: int = Field(default=120, ge=1)
    login_ip_rate_limit: int = Field(default=30, ge=1)
    login_pair_rate_limit: int = Field(default=5, ge=1)
    max_body_bytes: int = Field(default=65536, ge=4096, le=1048576)
    trust_alb_forwarded_for: bool = False
    email_mode: Literal["disabled", "ses"] = "disabled"
    aws_region: str = "ap-south-1"
    ses_sender_email: str = ""
    email_max_attempts: int = Field(default=8, ge=1, le=20)
    resume_backend: Literal["disabled", "local", "s3"] = "disabled"
    resume_local_dir: str = "./private_uploads"
    resume_s3_bucket: str = ""
    resume_s3_kms_key_id: str = ""

    @property
    def origins(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    @property
    def enabled_events(self) -> set[str]:
        return {x.strip() for x in self.open_events.split(",") if x.strip()}

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @model_validator(mode="after")
    def validate_settings(self):
        if not self.enabled_events.issubset(EVENT_CODES):
            raise ValueError("OPEN_EVENTS contains an unknown event code")
        if self.hackathon_min_team_size > self.hackathon_max_team_size:
            raise ValueError("Invalid hackathon team size limits")
        if self.startup_min_team_size > self.startup_max_team_size:
            raise ValueError("Invalid startup team size limits")
        for origin in self.origins:
            u = urlparse(origin)
            if u.scheme not in {"http", "https"} or not u.hostname or u.path or u.query or u.fragment or u.username or u.password or "*" in origin:
                raise ValueError("CORS_ORIGINS must contain exact origins, without trailing slashes")
        if self.is_production:
            if not self.database_url.startswith("postgresql+psycopg://"):
                raise ValueError("Production requires PostgreSQL via psycopg")
            database_options = parse_qs(urlparse(self.database_url).query)
            if database_options.get("sslmode") != ["verify-full"] or not database_options.get("sslrootcert"):
                raise ValueError("Production DATABASE_URL requires sslmode=verify-full and sslrootcert")
            if not self.origins or any(not x.startswith("https://") or urlparse(x).hostname in {"localhost", "127.0.0.1"} for x in self.origins):
                raise ValueError("Production requires explicit HTTPS frontend origins")
            if self.receipt_secret.startswith("development-"):
                raise ValueError("Use a randomly generated production RECEIPT_SECRET")
        if self.is_production and self.resume_backend == "local":
            raise ValueError("Private local resume storage is development-only")
        if self.resume_backend == "s3" and not self.resume_s3_bucket:
            raise ValueError("RESUME_S3_BUCKET is required for S3 resume uploads")
        if self.email_mode == "ses" and not self.ses_sender_email:
            raise ValueError("SES_SENDER_EMAIL is required in SES mode")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
