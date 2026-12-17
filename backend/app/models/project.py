from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import ProjectStatus, RoofType
from app.db.base import Base, TimestampMixin, str_enum

if TYPE_CHECKING:
    from app.models.quote import Quote
    from app.models.user import User


class Project(TimestampMixin, Base):
    __tablename__ = "projects"
    __table_args__ = (CheckConstraint("monthly_bill > 0", name="monthly_bill_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

    # Private: shown to installers only after their quote is accepted (see schemas/project.py).
    street_address: Mapped[str] = mapped_column(String(255))
    zip_code: Mapped[str] = mapped_column(String(10))
    state: Mapped[str] = mapped_column(String(2), index=True)
    monthly_bill: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    roof_type: Mapped[RoofType] = mapped_column(str_enum(RoofType, "roof_type"))
    note: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ProjectStatus] = mapped_column(
        str_enum(ProjectStatus, "project_status"), default=ProjectStatus.OPEN, index=True
    )

    owner: Mapped[User] = relationship(back_populates="projects")  # noqa: F821
    quotes: Mapped[list[Quote]] = relationship(  # noqa: F821
        back_populates="project", cascade="all, delete-orphan"
    )
