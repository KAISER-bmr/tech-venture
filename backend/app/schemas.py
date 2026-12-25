import re
from datetime import datetime
from typing import Annotated, Literal
from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints as SC, model_validator

def _phone(v):
    if not isinstance(v, str): return v
    d = re.sub(r"[\s\-().]", "", v)
    return "+91" + d if re.fullmatch(r"[6-9]\d{9}", d) else d

Text = Annotated[str, SC(strip_whitespace=True, min_length=1, max_length=200)]
Long = Annotated[str, SC(strip_whitespace=True, min_length=1, max_length=2000)]
Email = Annotated[str, SC(strip_whitespace=True, to_lower=True, max_length=254,
                          pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
Phone = Annotated[str, BeforeValidator(_phone), SC(pattern=r"^\+[1-9]\d{9,14}$")]
UploadKey = Annotated[str, SC(pattern=r"^pending/[0-9a-f]{32}\.pdf$")]
Url = Annotated[str, SC(strip_whitespace=True, max_length=300, pattern=r"^https?://\S+$")]

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Member(Strict):
    full_name: Text
    email: Email
    phone: Phone
    organization: Text | None = None
    year_or_status: Text

class Startup(Strict):
    startup_name: Text
    description: Long
    problem: Long
    solution: Long
    industry: Text
    stage: Text
    is_operating: bool
    link: Url | None = None

class Hackathon(Strict):
    title: Text
    domain: Text
    description: Long
    solution: Long
    tech_stack: Text
    experience: Long | None = None
    github_url: Url | None = None
    notes: Long | None = None

class TeamIn(Strict):
    events: list[Literal["startup", "hackathon"]] = Field(min_length=1, max_length=2)
    team_name: Text
    college: Text
    city: Text
    state: Text
    country: Text = "India"
    leader: Member
    members: list[Member] = Field(default_factory=list, max_length=9)
    startup: Startup | None = None
    hackathon: Hackathon | None = None
    pitch_deck_key: UploadKey | None = None
    consent: Literal[True]

    @model_validator(mode="after")
    def _check(self):
        if len(set(self.events)) != len(self.events):
            raise ValueError("events must not repeat")
        for ev, d in (("startup", self.startup), ("hackathon", self.hackathon)):
            if (ev in self.events) != (d is not None):
                raise ValueError(f"'{ev}' details are required exactly when '{ev}' is selected")
        if self.pitch_deck_key and "startup" not in self.events:
            raise ValueError("a pitch deck belongs to Startup Conclave")
        people = [self.leader, *self.members]
        if len({p.email for p in people}) < len(people) or len({p.phone for p in people}) < len(people):
            raise ValueError("team members must have different emails and phone numbers")
        return self

class JobFairIn(Strict):
    full_name: Text
    email: Email
    phone: Phone
    city: Text
    state: Text
    country: Text = "India"
    college: Text
    graduation_year: int = Field(ge=2000, le=2040)
    qualification: Text
    specialization: Text
    employment_status: Text
    skills: Long
    preferred_roles: Long
    experience: Long | None = None
    linkedin_url: Url
    portfolio_url: Url | None = None
    employment_type: Text
    resume_key: UploadKey | None = None
    consent: Literal[True]

class PresignIn(Strict):
    kind: Literal["resume", "pitch_deck"]

class LoginIn(Strict):
    email: Email
    password: Annotated[str, SC(min_length=1, max_length=200)]

class StatusIn(Strict):
    status: Literal["under_review", "approved", "rejected", "cancelled"]
    note: Annotated[str, SC(max_length=500)] | None = None

class EventPatch(Strict):
    registration_state: Literal["draft", "open", "closed"] | None = None
    opens_at: AwareDatetime | None = None
    closes_at: AwareDatetime | None = None
    min_team_size: int | None = Field(default=None, ge=1, le=20)
    max_team_size: int | None = Field(default=None, ge=1, le=20)
