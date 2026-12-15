"""Quote rules: submitting, editing, withdrawing and accepting.

Concurrency: every operation that changes a quote first locks its project row
(SELECT ... FOR UPDATE), always project before quote. So for one project these
operations run one after another, and each sees what the previous one committed:
  - two accepts cannot both succeed,
  - a quote cannot be added, edited or withdrawn while an accept is in flight,
  - once closed, a project takes no new quotes.
The partial unique index on quotes (one 'accepted' per project) backs this up in the database.
"""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.core.enums import ProjectStatus, QuoteStatus
from app.core.errors import ConflictError, NotFoundError
from app.models import Project, Quote, User
from app.schemas.quote import QuoteIn


def _lock_project(db: Session, project_id: int) -> Project | None:
    # populate_existing: use the row as locked now, not a copy cached earlier in the session.
    return db.scalar(
        select(Project)
        .where(Project.id == project_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def _lock_quote_with_project(db: Session, quote_id: int) -> tuple[Quote, Project]:
    project_id = db.scalar(select(Quote.project_id).where(Quote.id == quote_id))
    project = _lock_project(db, project_id) if project_id is not None else None
    quote = db.scalar(
        select(Quote).where(Quote.id == quote_id).with_for_update().execution_options(populate_existing=True)
    )
    if project is None or quote is None:
        raise NotFoundError("Quote not found")
    return quote, project


def _lock_own_changeable_quote(db: Session, installer: User, quote_id: int) -> Quote:
    quote, project = _lock_quote_with_project(db, quote_id)
    if quote.installer_id != installer.id:
        raise NotFoundError("Quote not found")
    if quote.status != QuoteStatus.PENDING:
        raise ConflictError(f"This quote is {quote.status.value} and can no longer be changed")
    if project.status != ProjectStatus.OPEN:
        raise ConflictError("This project is closed")
    return quote


# --- Installer -------------------------------------------------------------


def submit_quote(db: Session, installer: User, project_id: int, data: QuoteIn) -> Quote:
    project = _lock_project(db, project_id)
    if project is None:
        raise NotFoundError("Project not found")
    if project.status != ProjectStatus.OPEN:
        raise ConflictError("This project is closed and no longer takes quotes")
    quote = Quote(project_id=project.id, installer_id=installer.id, **data.model_dump())
    db.add(quote)
    db.commit()
    db.refresh(quote)
    return quote


def update_quote(db: Session, installer: User, quote_id: int, data: QuoteIn) -> Quote:
    quote = _lock_own_changeable_quote(db, installer, quote_id)
    for field, value in data.model_dump().items():
        setattr(quote, field, value)
    db.commit()
    db.refresh(quote)
    return quote


def withdraw_quote(db: Session, installer: User, quote_id: int) -> Quote:
    quote = _lock_own_changeable_quote(db, installer, quote_id)
    quote.status = QuoteStatus.WITHDRAWN
    db.commit()
    db.refresh(quote)
    return quote


def list_installer_quotes(db: Session, installer: User, status: QuoteStatus | None) -> Sequence[Quote]:
    query = (
        select(Quote)
        .where(Quote.installer_id == installer.id)
        .options(
            selectinload(Quote.project).selectinload(Project.quotes),
            selectinload(Quote.project).selectinload(Project.owner),
        )
        .order_by(Quote.updated_at.desc(), Quote.id.desc())
    )
    if status is not None:
        query = query.where(Quote.status == status)
    return db.scalars(query).all()


# --- Homeowner -------------------------------------------------------------


def accept_quote(
    db: Session, homeowner: User, quote_id: int, expected_updated_at: datetime | None = None
) -> Quote:
    """Accept one quote: it wins, every other pending quote is declined, the project closes."""
    quote, project = _lock_quote_with_project(db, quote_id)
    if project.owner_id != homeowner.id:
        raise NotFoundError("Quote not found")
    if project.status != ProjectStatus.OPEN:
        raise ConflictError("A quote has already been accepted for this project")
    if quote.status != QuoteStatus.PENDING:
        raise ConflictError(f"This quote is {quote.status.value} and cannot be accepted")
    if expected_updated_at is not None and expected_updated_at != quote.updated_at:
        raise ConflictError("The installer changed this quote since you loaded it. Please review it again.")

    quote.status = QuoteStatus.ACCEPTED
    project.status = ProjectStatus.CLOSED
    db.execute(
        update(Quote)
        .where(
            Quote.project_id == project.id,
            Quote.id != quote.id,
            Quote.status == QuoteStatus.PENDING,
        )
        .values(status=QuoteStatus.DECLINED)
    )
    db.commit()
    db.refresh(quote)
    return quote
