from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, PlainSerializer, Strict, StringConstraints

from app.core.money import to_cents
from app.core.us_states import normalize_state_code


class RequestModel(BaseModel):
    """Base for request bodies: unknown fields are an error, not silently dropped."""

    model_config = ConfigDict(extra="forbid")


# Exact decimal amounts go out as strings with 2 decimals ("21000.00"), never as floats.
Money = Annotated[Decimal, PlainSerializer(lambda d: str(to_cents(d)), return_type=str, when_used="json")]

# Integers only: refuse true/false and 2.0 instead of quietly coercing them.
StrictInt = Annotated[int, Strict()]

# Text with surrounding whitespace removed (so "   " fails a min_length=1 check).
Trimmed = Annotated[str, StringConstraints(strip_whitespace=True)]

# A US state code, normalised to upper case ("ca" -> "CA"); used in bodies and query strings.
StateCode = Annotated[str, AfterValidator(normalize_state_code)]
