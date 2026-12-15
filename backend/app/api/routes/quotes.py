from fastapi import APIRouter

from app.api.deps import Homeowner, Installer, SessionDep
from app.core.enums import QuoteStatus
from app.schemas.quote import AcceptRequest, QuoteForHomeowner, QuoteIn, QuoteRead, QuoteWithProject
from app.services import quotes as quote_service

router = APIRouter(prefix="/quotes", tags=["quotes"])


# --- Installer -------------------------------------------------------------


@router.get("/mine")
def my_quotes(db: SessionDep, user: Installer, status: QuoteStatus | None = None) -> list[QuoteWithProject]:
    return [
        QuoteWithProject.from_quote(q, user) for q in quote_service.list_installer_quotes(db, user, status)
    ]


@router.put("/{quote_id}")
def update_quote(quote_id: int, body: QuoteIn, db: SessionDep, user: Installer) -> QuoteRead:
    return QuoteRead.model_validate(quote_service.update_quote(db, user, quote_id, body))


@router.post("/{quote_id}/withdraw")
def withdraw_quote(quote_id: int, db: SessionDep, user: Installer) -> QuoteRead:
    return QuoteRead.model_validate(quote_service.withdraw_quote(db, user, quote_id))


# --- Homeowner -------------------------------------------------------------


@router.post("/{quote_id}/accept")
def accept_quote(
    quote_id: int, db: SessionDep, user: Homeowner, body: AcceptRequest | None = None
) -> QuoteForHomeowner:
    expected = body.expected_updated_at if body else None
    return QuoteForHomeowner.from_quote(quote_service.accept_quote(db, user, quote_id, expected))
