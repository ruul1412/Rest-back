import importlib.util
import unittest
from pathlib import Path
import uuid

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, select

from app.infrastructure.models.role_model import RoleModel


class PageMigrationTests(unittest.TestCase):
    def test_upgrade_adds_tables_constraints_and_preserves_existing_roles(self):
        migration_path = (
            Path(__file__).resolve().parents[1]
            / "alembic"
            / "versions"
            / "9f3c1a6d8b42_add_pages_and_role_pages.py"
        )
        spec = importlib.util.spec_from_file_location(
            "page_migration",
            migration_path,
        )
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)

        engine = create_engine("sqlite://")
        with engine.begin() as connection:
            RoleModel.__table__.create(connection)
            connection.execute(
                RoleModel.__table__.insert().values(
                    id=uuid.uuid4(),
                    name="Administrador",
                    code="admin",
                    is_deleted=False,
                )
            )
            context = MigrationContext.configure(connection)
            with Operations.context(context):
                migration.upgrade()
            self.assertEqual(
                connection.scalar(select(RoleModel.id).where(RoleModel.code == "admin"))
                is not None,
                True,
            )

        inspector = inspect(engine)
        self.assertIn("pages", inspector.get_table_names())
        self.assertIn("role_pages", inspector.get_table_names())
        self.assertEqual(
            {item["name"] for item in inspector.get_unique_constraints("pages")},
            {"uq_pages_code", "uq_pages_path"},
        )
        self.assertEqual(
            inspector.get_pk_constraint("role_pages")["constrained_columns"],
            ["role_code", "page_id"],
        )
        foreign_keys = inspector.get_foreign_keys("role_pages")
        self.assertEqual(len(foreign_keys), 2)
        self.assertEqual(
            {foreign_key["options"].get("ondelete") for foreign_key in foreign_keys},
            {"CASCADE", "RESTRICT"},
        )
        engine.dispose()

    def test_branches_page_migration_removes_only_matching_catalog_data(self):
        migration_path = (
            Path(__file__).resolve().parents[1]
            / "alembic"
            / "versions"
            / "c5a18e2d4b70_remove_branches_page.py"
        )
        spec = importlib.util.spec_from_file_location(
            "remove_branches_page_migration",
            migration_path,
        )
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)

        metadata = sa.MetaData()
        pages = sa.Table(
            "pages",
            metadata,
            sa.Column("id", sa.UUID(), primary_key=True),
            sa.Column("code", sa.String(80), nullable=False),
            sa.Column("path", sa.String(255), nullable=False),
            sa.Column("component_key", sa.String(50), nullable=False),
            sa.CheckConstraint(
                "component_key IN ('companies', 'branches')",
                name="ck_pages_component_key",
            ),
        )
        role_pages = sa.Table(
            "role_pages",
            metadata,
            sa.Column("role_code", sa.String(50), primary_key=True),
            sa.Column("page_id", sa.UUID(), primary_key=True),
        )

        engine = create_engine("sqlite://")
        branch_page_id = uuid.uuid4()
        companies_page_id = uuid.uuid4()
        with engine.begin() as connection:
            metadata.create_all(connection)
            connection.execute(
                pages.insert(),
                [
                    {
                        "id": branch_page_id,
                        "code": "branches",
                        "path": "/platform/companies/:companyId/branches",
                        "component_key": "branches",
                    },
                    {
                        "id": companies_page_id,
                        "code": "companies",
                        "path": "/platform/companies",
                        "component_key": "companies",
                    },
                ],
            )
            connection.execute(
                role_pages.insert(),
                [
                    {
                        "role_code": "super_admin",
                        "page_id": branch_page_id,
                    },
                    {
                        "role_code": "super_admin",
                        "page_id": companies_page_id,
                    },
                ],
            )

            context = MigrationContext.configure(connection)
            with Operations.context(context):
                migration.upgrade()

            self.assertEqual(
                connection.scalar(
                    select(sa.func.count()).select_from(pages).where(
                        pages.c.id == branch_page_id
                    )
                ),
                0,
            )
            self.assertEqual(
                connection.scalar(
                    select(sa.func.count()).select_from(role_pages).where(
                        role_pages.c.page_id == branch_page_id
                    )
                ),
                0,
            )
            self.assertEqual(
                connection.scalar(
                    select(sa.func.count()).select_from(pages)
                ),
                1,
            )
            self.assertEqual(
                connection.scalar(
                    select(sa.func.count()).select_from(role_pages)
                ),
                1,
            )
            component_check = next(
                constraint["sqltext"]
                for constraint in inspect(connection).get_check_constraints("pages")
                if constraint["name"] == "ck_pages_component_key"
            )
            self.assertNotIn("'branches'", component_check)

        engine.dispose()


if __name__ == "__main__":
    unittest.main()
