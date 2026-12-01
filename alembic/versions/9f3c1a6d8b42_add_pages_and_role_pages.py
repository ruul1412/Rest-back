"""Add page catalog and role-page assignments.

Revision ID: 9f3c1a6d8b42
Revises: 9a23fa6d557e
Create Date: 2026-11-27
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9f3c1a6d8b42"
down_revision: Union[str, Sequence[str], None] = "9a23fa6d557e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "pages",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("path", sa.String(length=255), nullable=False),
        sa.Column("icon", sa.String(length=40), nullable=False),
        sa.Column("component_key", sa.String(length=50), nullable=False),
        sa.Column("scope", sa.String(length=20), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "scope IN ('platform', 'branch')",
            name="ck_pages_scope",
        ),
        sa.CheckConstraint(
            "component_key IN ('branch_dashboard', 'platform_dashboard', 'tables', "
            "'categories', 'products', 'menu', 'orders', 'payments', 'companies', "
            "'branches', 'users')",
            name="ck_pages_component_key",
        ),
        sa.CheckConstraint(
            "icon IN ('laptop', 'table', 'newspaper', 'user', 'book', 'cart', "
            "'chart', 'cash_register', 'tags', 'building')",
            name="ck_pages_icon",
        ),
        sa.CheckConstraint(
            "path LIKE '/%' AND path NOT LIKE '//%'",
            name="ck_pages_path_absolute",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_pages_code"),
        sa.UniqueConstraint("path", name="uq_pages_path"),
    )
    op.create_table(
        "role_pages",
        sa.Column("role_code", sa.String(length=50), nullable=False),
        sa.Column("page_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["page_id"],
            ["pages.id"],
            name="fk_role_pages_page_id_pages",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["role_code"],
            ["roles.code"],
            name="fk_role_pages_role_code_roles",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("role_code", "page_id"),
    )
    op.create_index("ix_role_pages_page_id", "role_pages", ["page_id"])


def downgrade() -> None:
    op.drop_index("ix_role_pages_page_id", table_name="role_pages")
    op.drop_table("role_pages")
    op.drop_table("pages")
