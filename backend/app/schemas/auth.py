from typing import Self

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.core.enums import UserRole
from app.schemas.common import RequestModel, Trimmed


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: UserRole
    company_name: str | None


class RegisterRequest(RequestModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: Trimmed = Field(min_length=1, max_length=200)
    role: UserRole
    company_name: Trimmed | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def company_name_matches_role(self) -> Self:
        # Mirrors the ck_users_company_name_matches_role constraint on the users table.
        if self.role == UserRole.INSTALLER and not self.company_name:
            raise ValueError("company_name is required for installers")
        if self.role == UserRole.HOMEOWNER and self.company_name is not None:
            raise ValueError("company_name must not be provided for homeowners")
        return self


class LoginRequest(RequestModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead
