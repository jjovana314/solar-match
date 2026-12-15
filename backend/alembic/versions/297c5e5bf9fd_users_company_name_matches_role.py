"""users company_name matches role

Revision ID: 297c5e5bf9fd
Revises: 6c6cc227de20
Create Date: 2026-12-15 18:31:15.806651

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '297c5e5bf9fd'
down_revision: Union[str, Sequence[str], None] = '6c6cc227de20'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


CONDITION = (
    "(role = 'installer' AND company_name IS NOT NULL AND company_name <> '')"
    " OR (role = 'homeowner' AND company_name IS NULL)"
)


def upgrade() -> None:
    """Upgrade schema."""
    # Name is expanded by the naming convention to ck_users_company_name_matches_role.
    op.create_check_constraint(op.f("ck_users_company_name_matches_role"), "users", CONDITION)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f("ck_users_company_name_matches_role"), "users", type_="check")
