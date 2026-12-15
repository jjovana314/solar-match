from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import US_STATES, ProjectStatus, QuoteStatus, RoofType
from app.models import Project, User
from app.schemas.common import Money, RequestModel, Trimmed


class ProjectCreate(RequestModel):
    street_address: Trimmed = Field(min_length=1, max_length=255)
    zip_code: Trimmed = Field(pattern=r"^\d{5}(-\d{4})?$")
    state: Trimmed = Field(description="Two-letter US state code, e.g. CA")
    monthly_bill: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    roof_type: RoofType
    note: Trimmed | None = Field(default=None, max_length=2000)

    @field_validator("state")
    @classmethod
    def valid_state(cls, v: str) -> str:
        v = v.upper()
        if v not in US_STATES:
            raise ValueError("must be a two-letter US state code, e.g. CA")
        return v

    @field_validator("note")
    @classmethod
    def blank_note_is_none(cls, v: str | None) -> str | None:
        return v or None


class _ProjectBase(BaseModel):
    """Fields every viewer may see. Deliberately has no street_address."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    zip_code: str
    state: str
    monthly_bill: Money
    roof_type: RoofType
    note: str | None
    status: ProjectStatus
    created_at: datetime


class ProjectRead(_ProjectBase):
    """The owning homeowner's view."""

    street_address: str
    quote_count: int  # quotes the homeowner can compare (excludes withdrawn)
    accepted_quote_id: int | None

    @classmethod
    def from_project(cls, project: Project) -> ProjectRead:
        return cls.model_validate(
            {
                **_ProjectBase.model_validate(project).model_dump(),
                "street_address": project.street_address,
                "quote_count": sum(q.status != QuoteStatus.WITHDRAWN for q in project.quotes),
                "accepted_quote_id": next(
                    (q.id for q in project.quotes if q.status == QuoteStatus.ACCEPTED), None
                ),
            }
        )


class ProjectForInstaller(_ProjectBase):
    """An installer's view. Address and contact stay None until one of *their* quotes is accepted."""

    street_address: str | None = None
    homeowner_name: str | None = None
    homeowner_email: str | None = None
    my_quote_count: int  # this installer's non-withdrawn quotes on the project

    @classmethod
    def from_project(cls, project: Project, installer: User) -> ProjectForInstaller:
        mine = [q for q in project.quotes if q.installer_id == installer.id]
        data = _ProjectBase.model_validate(project).model_dump()
        data["my_quote_count"] = sum(q.status != QuoteStatus.WITHDRAWN for q in mine)

        # The single place where the address is revealed to an installer.
        if any(q.status == QuoteStatus.ACCEPTED for q in mine):
            data |= {
                "street_address": project.street_address,
                "homeowner_name": project.owner.full_name,
                "homeowner_email": project.owner.email,
            }
        return cls.model_validate(data)
