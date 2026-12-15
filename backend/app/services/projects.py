"""Project rules: who may see which project, and how quotes on it are listed."""

from collections.abc import Sequence
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.enums import ProjectStatus, QuoteStatus
from app.core.errors import NotFoundError
from app.models import Project, Quote, User
from app.schemas.project import ProjectCreate


class QuoteSort(StrEnum):
    TOTAL_PRICE = "total_price"
    PRICE_PER_WATT = "price_per_watt"
    WARRANTY = "warranty"


# Cheapest first for prices, longest warranty first; ties fall back to price, then oldest.
_QUOTE_ORDER = {
    QuoteSort.TOTAL_PRICE: (Quote.total_price.asc(),),
    QuoteSort.PRICE_PER_WATT: (Quote.price_per_watt.asc(), Quote.total_price.asc()),
    QuoteSort.WARRANTY: (Quote.warranty_years.desc(), Quote.total_price.asc()),
}

_WITH_QUOTES_AND_OWNER = (selectinload(Project.quotes), selectinload(Project.owner))


def _not_found() -> NotFoundError:
    return NotFoundError("Project not found")


# --- Homeowner -------------------------------------------------------------


def create_project(db: Session, owner: User, data: ProjectCreate) -> Project:
    project = Project(owner_id=owner.id, **data.model_dump())
    db.add(project)
    db.commit()
    return get_owned_project(db, owner, project.id)


def list_owned_projects(db: Session, owner: User) -> Sequence[Project]:
    return db.scalars(
        select(Project)
        .where(Project.owner_id == owner.id)
        .options(*_WITH_QUOTES_AND_OWNER)
        .order_by(Project.created_at.desc(), Project.id.desc())
    ).all()


def get_owned_project(db: Session, owner: User, project_id: int) -> Project:
    project = db.scalar(
        select(Project)
        .where(Project.id == project_id, Project.owner_id == owner.id)
        .options(*_WITH_QUOTES_AND_OWNER)
    )
    if project is None:
        raise _not_found()
    return project


def list_quotes_for_owner(db: Session, owner: User, project_id: int, sort: QuoteSort) -> Sequence[Quote]:
    """Quotes the homeowner can compare: everything except withdrawn ones."""
    get_owned_project(db, owner, project_id)
    return db.scalars(
        select(Quote)
        .where(Quote.project_id == project_id, Quote.status != QuoteStatus.WITHDRAWN)
        .options(selectinload(Quote.installer))
        .order_by(*_QUOTE_ORDER[sort], Quote.id.asc())
    ).all()


# --- Installer -------------------------------------------------------------


def list_open_projects(db: Session, state: str | None) -> Sequence[Project]:
    query = (
        select(Project)
        .where(Project.status == ProjectStatus.OPEN)
        .options(*_WITH_QUOTES_AND_OWNER)
        .order_by(Project.created_at.desc(), Project.id.desc())
    )
    if state:
        query = query.where(Project.state == state)
    return db.scalars(query).all()


def get_project_for_installer(db: Session, installer: User, project_id: int) -> Project:
    """Installers may look at open projects, and at closed ones they quoted on."""
    project = db.scalar(select(Project).where(Project.id == project_id).options(*_WITH_QUOTES_AND_OWNER))
    if project is None:
        raise _not_found()
    has_quoted = any(q.installer_id == installer.id for q in project.quotes)
    if project.status != ProjectStatus.OPEN and not has_quoted:
        raise _not_found()
    return project
