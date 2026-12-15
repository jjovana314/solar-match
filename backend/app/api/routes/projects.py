from typing import Annotated

from fastapi import APIRouter, Query, status
from pydantic import BeforeValidator

from app.api.deps import CurrentUser, Homeowner, Installer, SessionDep
from app.core.enums import UserRole
from app.schemas.common import StateCode
from app.schemas.project import ProjectCreate, ProjectForInstaller, ProjectRead
from app.schemas.quote import QuoteForHomeowner, QuoteIn, QuoteRead
from app.services import projects as project_service
from app.services import quotes as quote_service
from app.services.projects import QuoteSort

router = APIRouter(prefix="/projects", tags=["projects"])

# "?state=" (empty) means all states; anything else must be a known state code.
StateFilter = Annotated[
    StateCode | None,
    BeforeValidator(lambda v: v or None),
    Query(description="Two-letter US state code, e.g. CA"),
]


# --- Homeowner -------------------------------------------------------------


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(body: ProjectCreate, db: SessionDep, user: Homeowner) -> ProjectRead:
    return ProjectRead.from_project(project_service.create_project(db, user, body))


@router.get("/mine")
def my_projects(db: SessionDep, user: Homeowner) -> list[ProjectRead]:
    return [ProjectRead.from_project(p) for p in project_service.list_owned_projects(db, user)]


@router.get("/{project_id}/quotes")
def project_quotes(
    project_id: int, db: SessionDep, user: Homeowner, sort: QuoteSort = QuoteSort.TOTAL_PRICE
) -> list[QuoteForHomeowner]:
    quotes = project_service.list_quotes_for_owner(db, user, project_id, sort)
    return [QuoteForHomeowner.from_quote(q) for q in quotes]


# --- Installer -------------------------------------------------------------


@router.get("/open")
def open_projects(db: SessionDep, user: Installer, state: StateFilter = None) -> list[ProjectForInstaller]:
    projects = project_service.list_open_projects(db, state)
    return [ProjectForInstaller.from_project(p, user) for p in projects]


@router.post("/{project_id}/quotes", status_code=status.HTTP_201_CREATED)
def submit_quote(project_id: int, body: QuoteIn, db: SessionDep, user: Installer) -> QuoteRead:
    return QuoteRead.model_validate(quote_service.submit_quote(db, user, project_id, body))


# --- Either role -----------------------------------------------------------


@router.get("/{project_id}")
def get_project(project_id: int, db: SessionDep, user: CurrentUser) -> ProjectRead | ProjectForInstaller:
    if user.role == UserRole.HOMEOWNER:
        return ProjectRead.from_project(project_service.get_owned_project(db, user, project_id))
    project = project_service.get_project_for_installer(db, user, project_id)
    return ProjectForInstaller.from_project(project, user)
