from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Numeric, String, Text, func, text
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core import money
from app.core.enums import QuoteStatus
from app.db.base import Base, TimestampMixin, str_enum

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.user import User


class Quote(TimestampMixin, Base):
    __tablename__ = "quotes"
    __table_args__ = (
        CheckConstraint("system_size_kw > 0", name="system_size_positive"),
        CheckConstraint("total_price > 0", name="total_price_positive"),
        CheckConstraint("panel_count > 0", name="panel_count_positive"),
        CheckConstraint("warranty_years >= 0", name="warranty_non_negative"),
        CheckConstraint("annual_production_kwh > 0", name="production_positive"),
        # One winner: at most one accepted quote per project, enforced by the database.
        Index(
            "uq_quotes_one_accepted_per_project",
            "project_id",
            unique=True,
            postgresql_where=text("status = 'accepted'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    installer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

    system_size_kw: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    panel_manufacturer: Mapped[str] = mapped_column(String(120))
    panel_count: Mapped[int] = mapped_column(Integer)
    warranty_years: Mapped[int] = mapped_column(Integer)
    annual_production_kwh: Mapped[int] = mapped_column(Integer)
    message: Mapped[str | None] = mapped_column(Text)
    status: Mapped[QuoteStatus] = mapped_column(
        str_enum(QuoteStatus, "quote_status"), default=QuoteStatus.PENDING, index=True
    )

    project: Mapped[Project] = relationship(back_populates="quotes")  # noqa: F821
    installer: Mapped[User] = relationship(back_populates="quotes")  # noqa: F821

    @hybrid_property
    def price_per_watt(self) -> Decimal:
        return money.price_per_watt(self.total_price, self.system_size_kw)

    @price_per_watt.inplace.expression
    @classmethod
    def _price_per_watt_sql(cls):
        # Same formula and rounding in SQL, so sorting matches the value clients see.
        return func.round(cls.total_price / (cls.system_size_kw * 1000), 2)
