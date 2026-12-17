from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import UserRole
from app.db.base import Base, TimestampMixin, str_enum

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.quote import Quote


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        # Installers must have a company name; homeowners must not have one.
        CheckConstraint(
            "(role = 'installer' AND company_name IS NOT NULL AND company_name <> '')"
            " OR (role = 'homeowner' AND company_name IS NULL)",
            name="company_name_matches_role",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(200))
    role: Mapped[UserRole] = mapped_column(str_enum(UserRole, "user_role"))
    # Installers only: the company name homeowners see on quotes.
    company_name: Mapped[str | None] = mapped_column(String(200))

    projects: Mapped[list[Project]] = relationship(back_populates="owner")  # noqa: F821
    quotes: Mapped[list[Quote]] = relationship(back_populates="installer")  # noqa: F821
