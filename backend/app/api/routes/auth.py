from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, SessionDep
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])

_EMAIL_TAKEN = HTTPException(status.HTTP_409_CONFLICT, detail="An account with this email already exists")


def _token_for(user: User) -> TokenResponse:
    return TokenResponse(access_token=create_access_token(user.id), user=UserRead.model_validate(user))


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: SessionDep) -> TokenResponse:
    # Emails are stored lower-case; the unique index then makes them case-insensitive.
    email = body.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise _EMAIL_TAKEN
    user = User(
        email=email,
        hashed_password=hash_password(body.password),
        full_name=body.full_name,
        role=body.role,
        company_name=body.company_name,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # registered concurrently with the same email
        db.rollback()
        raise _EMAIL_TAKEN from None
    db.refresh(user)
    return _token_for(user)


@router.post("/login")
def login(body: LoginRequest, db: SessionDep) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    return _token_for(user)


@router.get("/me")
def me(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user)
