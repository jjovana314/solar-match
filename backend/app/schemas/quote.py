from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import QuoteStatus
from app.models import Quote, User
from app.schemas.common import Money, RequestModel, StrictInt, Trimmed
from app.schemas.project import ProjectForInstaller


class QuoteIn(RequestModel):
    """Body for submitting a quote, and for editing one (all fields are sent again)."""

    system_size_kw: Decimal = Field(gt=0, max_digits=8, decimal_places=2, description="kW, e.g. 7.5")
    total_price: Decimal = Field(gt=0, max_digits=12, decimal_places=2, description="USD")
    panel_manufacturer: Trimmed = Field(min_length=1, max_length=120)
    panel_count: StrictInt = Field(gt=0, le=10_000)
    warranty_years: StrictInt = Field(ge=0, le=50)
    annual_production_kwh: StrictInt = Field(gt=0, le=10_000_000)
    message: Trimmed | None = Field(default=None, max_length=2000)

    @field_validator("message")
    @classmethod
    def blank_message_is_none(cls, v: str | None) -> str | None:
        return v or None


class AcceptRequest(RequestModel):
    # The quote version the homeowner was looking at. If the installer edited it since,
    # the accept is refused so nobody accepts a price they have not seen.
    expected_updated_at: datetime | None = None


class QuoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    system_size_kw: Money
    total_price: Money
    price_per_watt: Money
    panel_manufacturer: str
    panel_count: int
    warranty_years: int
    annual_production_kwh: int
    message: str | None
    status: QuoteStatus
    created_at: datetime
    updated_at: datetime


class QuoteForHomeowner(QuoteRead):
    installer_company: str

    @classmethod
    def from_quote(cls, quote: Quote) -> QuoteForHomeowner:
        return cls.model_validate(
            {
                **QuoteRead.model_validate(quote).model_dump(),
                "installer_company": quote.installer.company_name or quote.installer.full_name,
            }
        )


class QuoteWithProject(QuoteRead):
    """An installer's own quote together with their view of the project."""

    project: ProjectForInstaller

    @classmethod
    def from_quote(cls, quote: Quote, installer: User) -> QuoteWithProject:
        return cls.model_validate(
            {
                **QuoteRead.model_validate(quote).model_dump(),
                "project": ProjectForInstaller.from_project(quote.project, installer),
            }
        )
