"""Remove the standalone branches page from the page catalog.

Revision ID: c5a18e2d4b70
Revises: 9f3c1a6d8b42
Create Date: 2026-11-27
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c5a18e2d4b70"
down_revision: Union[str, Sequence[str], None] = "9f3c1a6d8b42"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_COMPONENT_KEYS = (
    "'branch_dashboard', 'platform_dashboard', 'tables', 'categories', "
    "'products', 'menu', 'orders', 'payments', 'companies', 'users'"
)
_OLD_COMPONENT_KEYS = (
    "'branch_dashboard', 'platform_dashboard', 'tables', 'categories', "
    "'products', 'menu', 'orders', 'payments', 'companies', 'branches', 'users'"
)
_BRANCH_PAGE_PATH = "/platform/companies/:companyId/branches"


def _branch_page_filter(pages: sa.Table) -> sa.ColumnElement[bool]:
    return sa.or_(
        pages.c.code == "branches",
        pages.c.path == _BRANCH_PAGE_PATH,
        pages.c.component_key == "branches",
    )


def upgrade() -> None:
    bind = op.get_bind()
    pages = sa.table(
        "pages",
        sa.column("id", sa.UUID()),
        sa.column("code", sa.String()),
        sa.column("path", sa.String()),
        sa.column("component_key", sa.String()),
    )
    role_pages = sa.table(
        "role_pages",
        sa.column("page_id", sa.UUID()),
    )
    branch_page_ids = sa.select(pages.c.id).where(_branch_page_filter(pages))

    bind.execute(
        sa.delete(role_pages).where(role_pages.c.page_id.in_(branch_page_ids))
    )
    bind.execute(sa.delete(pages).where(_branch_page_filter(pages)))

    with op.batch_alter_table("pages") as batch_op:
        batch_op.drop_constraint("ck_pages_component_key", type_="check")
        batch_op.create_check_constraint(
            "ck_pages_component_key",
            f"component_key IN ({_COMPONENT_KEYS})",
        )


def downgrade() -> None:
    with op.batch_alter_table("pages") as batch_op:
        batch_op.drop_constraint("ck_pages_component_key", type_="check")
        batch_op.create_check_constraint(
            "ck_pages_component_key",
            f"component_key IN ({_OLD_COMPONENT_KEYS})",
        )
