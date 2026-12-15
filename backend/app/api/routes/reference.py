"""Reference data the frontend loads instead of hard-coding it."""

from fastapi import APIRouter, Response

from app.core.us_states import US_STATES
from app.schemas.reference import UsState

router = APIRouter(prefix="/reference", tags=["reference"])

_US_STATES = [UsState(code=code, name=name) for code, name in US_STATES.items()]


@router.get("/us-states")
def us_states(response: Response) -> list[UsState]:
    """All valid state codes with display names, alphabetical by name. Public, rarely changes."""
    response.headers["Cache-Control"] = "public, max-age=86400"
    return _US_STATES
