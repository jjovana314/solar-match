"""Demo data for trying the app: fixed logins, projects in several states, quotes in every status.

    uv run python -m app.seed                       # local
    docker compose exec backend python -m app.seed  # Docker (runs automatically there)

Idempotent: does nothing if the demo homeowner already exists. Goes through the real
services, so the data obeys the same rules as normal use.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import UserRole
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User
from app.schemas.project import ProjectCreate
from app.schemas.quote import QuoteIn
from app.services import projects as project_service
from app.services import quotes as quote_service

DEMO_PASSWORD = "demo-password"


def _user(db: Session, email: str, full_name: str, role: UserRole, company: str | None = None) -> User:
    user = User(
        email=email,
        hashed_password=hash_password(DEMO_PASSWORD),
        full_name=full_name,
        role=role,
        company_name=company,
    )
    db.add(user)
    db.commit()
    return user


def _quote(db: Session, installer: User, project_id: int, **fields) -> int:
    defaults = {"panel_manufacturer": "REC", "warranty_years": 25, "message": None}
    return quote_service.submit_quote(db, installer, project_id, QuoteIn(**{**defaults, **fields})).id


def seed(db: Session) -> bool:
    """Create the demo data. Returns False if it was already there."""
    if db.scalar(select(User.id).where(User.email == "homeowner@example.com")):
        return False

    dana = _user(db, "homeowner@example.com", "Dana Homeowner", UserRole.HOMEOWNER)
    sam = _user(db, "homeowner2@example.com", "Sam Rivera", UserRole.HOMEOWNER)
    bright = _user(db, "installer@example.com", "Ivan Petrov", UserRole.INSTALLER, "BrightPeak Solar")
    harbor = _user(db, "installer2@example.com", "Ines Moreau", UserRole.INSTALLER, "SunHarbor Energy")

    def project(owner: User, **fields) -> int:
        return project_service.create_project(db, owner, ProjectCreate(**fields)).id

    # Dana: one open project with quotes to compare and accept...
    open_id = project(
        dana,
        street_address="9 Harbor Way",
        zip_code="78701",
        state="TX",
        monthly_bill="145.20",
        roof_type="metal",
        note="Some afternoon shade from a neighbour's tree.",
    )
    _quote(
        db,
        bright,
        open_id,
        system_size_kw="6",
        total_price="17400",
        panel_count=15,
        annual_production_kwh=9600,
        message="Includes monitoring app and critter guard.",
    )
    _quote(
        db,
        bright,
        open_id,
        system_size_kw="8",
        total_price="21600",
        panel_count=20,
        annual_production_kwh=12800,
        message="Larger option sized for a future EV.",
    )
    _quote(
        db,
        harbor,
        open_id,
        system_size_kw="6.4",
        total_price="16900",
        panel_manufacturer="Qcells",
        panel_count=16,
        warranty_years=30,
        annual_production_kwh=10100,
    )
    withdrawn = _quote(
        db,
        harbor,
        open_id,
        system_size_kw="5",
        total_price="15500",
        panel_count=13,
        annual_production_kwh=8000,
    )
    quote_service.withdraw_quote(db, harbor, withdrawn)

    # ...and one already decided (SunHarbor won, BrightPeak was declined).
    closed_id = project(
        dana,
        street_address="742 Evergreen Terrace",
        zip_code="95814",
        state="CA",
        monthly_bill="210.00",
        roof_type="tile",
    )
    _quote(
        db,
        bright,
        closed_id,
        system_size_kw="8",
        total_price="24000",
        panel_count=20,
        annual_production_kwh=11800,
    )
    winner = _quote(
        db,
        harbor,
        closed_id,
        system_size_kw="7.5",
        total_price="21000",
        panel_manufacturer="Qcells",
        panel_count=19,
        warranty_years=30,
        annual_production_kwh=11000,
    )
    quote_service.accept_quote(db, dana, winner)

    # Sam: open projects in other states, no quotes yet, for installers to browse.
    project(
        sam,
        street_address="18 Juniper Ct",
        zip_code="85004",
        state="AZ",
        monthly_bill="265.40",
        roof_type="tile",
        note="Two-story home, west-facing roof. Interested in battery storage.",
    )
    project(
        sam,
        street_address="3 Lakeview Rd",
        zip_code="97201",
        state="OR",
        monthly_bill="132.00",
        roof_type="asphalt_shingle",
    )
    return True


def main() -> None:
    with SessionLocal() as db:
        created = seed(db)
    print("Demo data created." if created else "Demo data already present; nothing to do.")


if __name__ == "__main__":
    main()
