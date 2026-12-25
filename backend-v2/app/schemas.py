"""Contracts for the saved demo frontend and the detailed teammate backend."""
import re
from typing import Annotated, Literal

from pydantic import (
    BaseModel, BeforeValidator, ConfigDict, EmailStr, Field, HttpUrl,
    StrictBool, StringConstraints, field_validator, model_validator,
)

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
OptionalLong = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Status = Literal["submitted", "under_review", "approved", "rejected", "cancelled"]
EventType = Literal["Hackathon", "Startup Conclave", "Job Fair Candidate", "Job Fair Recruiter"]
EventCode = Literal["hackathon", "startup", "job_fair", "job_fair_recruiter"]


def clean_phone(value):
    if not isinstance(value, str):
        return value
    value = re.sub(r"[\s\-().]", "", value)
    if re.fullmatch(r"[6-9]\d{9}", value):
        value = "+91" + value
    return value


Phone = Annotated[str, BeforeValidator(clean_phone), StringConstraints(pattern=r"^\+[1-9]\d{9,14}$")]
Email = Annotated[EmailStr, BeforeValidator(lambda x: x.strip().lower() if isinstance(x, str) else x)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ConsentModel(StrictModel):
    consent: StrictBool

    @field_validator("consent")
    @classmethod
    def must_consent(cls, value):
        if not value:
            raise ValueError("Consent is required")
        return value


class DemoRegistration(ConsentModel):
    """Exact raw form state from saved src/App.tsx, not simulated client IDs."""
    event: EventType
    name: Text
    email: Email
    phone: Phone
    college: OptionalText = ""
    team: OptionalText = ""
    extra: OptionalLong = ""


class Member(StrictModel):
    full_name: Text
    email: Email
    phone: Phone
    organization: Text | None = None
    year_or_status: Text


class Startup(StrictModel):
    startup_name: Text
    description: Long
    problem: Long
    solution: Long
    industry: Text
    stage: Text
    is_operating: StrictBool
    link: HttpUrl | None = None


class Hackathon(StrictModel):
    title: Text
    domain: Text
    description: Long
    solution: Long
    tech_stack: Text
    experience: Long | None = None
    github_url: HttpUrl | None = None
    notes: Long | None = None


class TeamRegistration(ConsentModel):
    events: list[Literal["startup", "hackathon"]] = Field(min_length=1, max_length=2)
    team_name: Text
    college: Text
    city: Short
    state: Short
    country: Short = "India"
    leader: Member
    members: list[Member] = Field(default_factory=list, max_length=9)
    startup: Startup | None = None
    hackathon: Hackathon | None = None

    @model_validator(mode="after")
    def validate_team(self):
        if len(set(self.events)) != len(self.events):
            raise ValueError("Events must not repeat")
        for code, details in (("startup", self.startup), ("hackathon", self.hackathon)):
            if (code in self.events) != (details is not None):
                raise ValueError(f"{code} details must match the selected events")
        people = [self.leader, *self.members]
        if len({p.email for p in people}) != len(people) or len({p.phone for p in people}) != len(people):
            raise ValueError("Team members need distinct email addresses and phone numbers")
        return self


class JobFairRegistration(ConsentModel):
    full_name: Text
    email: Email
    phone: Phone
    city: Short
    state: Short
    country: Short = "India"
    college: Text
    graduation_year: int = Field(ge=1990, le=2100, strict=True)
    qualification: Text
    specialization: Text
    employment_status: Text
    skills: Long
    preferred_roles: Long
    experience: Long | None = None
    linkedin_url: HttpUrl
    portfolio_url: HttpUrl | None = None
    employment_type: Text


class RecruiterRegistration(ConsentModel):
    full_name: Text
    email: Email
    phone: Phone
    company_name: Text
    hiring_roles: Long
    organization: Text | None = None
    website: HttpUrl | None = None


class AdminLogin(StrictModel):
    email: Email
    password: Annotated[str, StringConstraints(min_length=1, max_length=256)]


class StatusUpdate(StrictModel):
    status: Status | Literal["Submitted", "Under review", "Approved", "Rejected"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class Lookup(StrictModel):
    registration_id: Annotated[str, StringConstraints(min_length=5, max_length=40)]
    lookup_token: Annotated[str, StringConstraints(min_length=32, max_length=128)]
