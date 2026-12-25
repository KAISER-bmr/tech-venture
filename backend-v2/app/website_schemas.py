"""Actual PCU website forms, independently validated from the legacy/demo API."""
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from app.schemas import ConsentModel, Email, Phone, StrictModel

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
OrganizationName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
IdeaName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
IdeaDescription = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)]
OrganizationType = Literal["University", "College", "Company", "Other"]


class WebsiteParticipant(StrictModel):
    full_name: Name
    email: Email
    phone: Phone
    organization_type: OrganizationType | None = None
    organization_name: OrganizationName | None = None

    @model_validator(mode="after")
    def paired_organization(self):
        if (self.organization_type is None) != (self.organization_name is None):
            raise ValueError("Provide both organization type and organization name, or leave both empty.")
        return self


def validate_roster(people: list[WebsiteParticipant]):
    if any(p.organization_name is None or p.organization_type is None for p in people):
        raise ValueError("Organization information is required for every team participant.")
    if len({p.email for p in people}) != len(people):
        raise ValueError("Each participant must use a different email address.")
    if len({p.phone for p in people}) != len(people):
        raise ValueError("Each participant must use a different phone number.")


class WebsiteHackathon(ConsentModel):
    team_name: Name
    leader: WebsiteParticipant
    members: list[WebsiteParticipant] = Field(min_length=1, max_length=3)

    @model_validator(mode="after")
    def check_roster(self):
        validate_roster([self.leader, *self.members])
        return self


class WebsiteStartup(ConsentModel):
    mode: Literal["individual", "team"]
    team_name: Name | None = None
    participant: WebsiteParticipant
    members: list[WebsiteParticipant] = Field(default_factory=list, max_length=3)
    startup_name: IdeaName | None = None
    startup_description: IdeaDescription | None = None

    @model_validator(mode="after")
    def check_mode(self):
        if self.mode == "individual" and (self.team_name is not None or self.members):
            raise ValueError("Individual registration cannot include a team name or additional members.")
        if self.mode == "team" and (self.team_name is None or not 1 <= len(self.members) <= 3):
            raise ValueError("Team registration requires a team name and 2–4 participants in total.")
        validate_roster([self.participant, *self.members])
        return self


class WebsiteJobFair(ConsentModel):
    participant: WebsiteParticipant
