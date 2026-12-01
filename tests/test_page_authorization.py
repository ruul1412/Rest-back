import unittest
import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.infrastructure.models
from app.core.database import Base, get_db
from app.infrastructure.db.seed_pages import INITIAL_ASSIGNMENTS, seed_pages
from app.infrastructure.models.page_model import PageModel
from app.infrastructure.models.branch_model import BranchModel
from app.infrastructure.models.company_model import CompanyModel
from app.infrastructure.models.role_model import RoleModel
from app.infrastructure.models.role_page_model import RolePageModel
from app.interfaces.dependencies.auth_dependencies import get_current_auth_context
from app.interfaces.routes.branch_routes import router as branches_router
from app.interfaces.routes.page_routes import router as pages_router
from app.interfaces.routes.role_page_routes import router as role_pages_router


class PageAuthorizationApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)

        with self.session_factory() as db:
            db.add_all(
                RoleModel(name=role_code, code=role_code)
                for role_code in INITIAL_ASSIGNMENTS
            )
            db.commit()
            seed_pages(db)
            self.page_ids = {
                page.code: page.id
                for page in db.query(PageModel).all()
            }

        self.context = {
            "payload": {
                "scope": "platform",
                "role_code": "super_admin",
            }
        }
        app = FastAPI()
        app.include_router(pages_router)
        app.include_router(role_pages_router)
        app.include_router(branches_router)
        app.dependency_overrides[get_db] = self.override_get_db
        app.dependency_overrides[get_current_auth_context] = self.get_auth_context
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.addCleanup(self.engine.dispose)

    def override_get_db(self):
        with self.session_factory() as db:
            yield db

    def get_auth_context(self):
        return self.context

    def use_actor(self, scope: str, role_code: str):
        self.context = {
            "payload": {
                "scope": scope,
                "role_code": role_code,
            }
        }

    def test_platform_catalog_crud_and_assigned_delete_conflict(self):
        pages = self.client.get("/pages")
        self.assertEqual(pages.status_code, 200)
        self.assertEqual(len(pages.json()), 11)
        self.assertNotIn("branches", {page["code"] for page in pages.json()})
        self.assertIn("is_active", pages.json()[0])

        payload = {
            "code": "analytics",
            "name": "Analítica",
            "path": "/analytics",
            "icon": "chart",
            "component_key": "platform_dashboard",
            "scope": "platform",
            "sort_order": 90,
            "is_active": True,
        }
        created = self.client.post("/pages", json=payload)
        self.assertEqual(created.status_code, 201)
        page_id = created.json()["id"]

        fetched = self.client.get(f"/pages/{page_id}")
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["code"], "analytics")

        payload["name"] = "Analítica ejecutiva"
        payload["is_active"] = False
        updated = self.client.put(f"/pages/{page_id}", json=payload)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["name"], "Analítica ejecutiva")
        self.assertFalse(updated.json()["is_active"])

        deleted = self.client.delete(f"/pages/{page_id}")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(
            self.client.get(f"/pages/{page_id}").status_code,
            404,
        )

        assigned_delete = self.client.delete(
            f"/pages/{self.page_ids['branch_dashboard']}"
        )
        self.assertEqual(assigned_delete.status_code, 409)

    def test_catalog_rejects_route_collisions_and_unknown_components(self):
        colliding_route = {
            "code": "company_branches",
            "name": "Otra lista de empresas",
            "path": "/platform/companies",
            "icon": "building",
            "component_key": "companies",
            "scope": "platform",
        }
        self.assertEqual(
            self.client.post("/pages", json=colliding_route).status_code,
            409,
        )

        colliding_route["path"] = "/new-page"
        colliding_route["component_key"] = "branches"
        self.assertEqual(
            self.client.post("/pages", json=colliding_route).status_code,
            422,
        )

        colliding_route["component_key"] = "companies"
        colliding_route["path"] = "missing-leading-slash"
        self.assertEqual(
            self.client.post("/pages", json=colliding_route).status_code,
            422,
        )

    def test_assigned_page_cannot_change_to_another_scope(self):
        page_id = self.page_ids["tables"]
        payload = {
            "code": "tables",
            "name": "Mesas",
            "path": "/tables",
            "icon": "table",
            "component_key": "tables",
            "scope": "platform",
            "sort_order": 20,
            "is_active": True,
        }
        response = self.client.put(f"/pages/{page_id}", json=payload)
        self.assertEqual(response.status_code, 409)

    def test_platform_admin_can_manage_assignments_for_both_scopes(self):
        platform_result = self.client.put(
            "/role-pages/super_admin",
            json={"page_ids": [str(self.page_ids["platform_dashboard"])]},
        )
        self.assertEqual(platform_result.status_code, 200)

        branch_result = self.client.put(
            "/role-pages/admin",
            json={"page_ids": [str(self.page_ids["branch_dashboard"])]},
        )
        self.assertEqual(branch_result.status_code, 200)
        self.assertEqual(
            self._assigned_ids("admin"),
            [self.page_ids["branch_dashboard"]],
        )

    def test_branch_admin_cannot_read_or_mutate_the_page_catalog(self):
        self.use_actor("branch", "admin")
        self.assertEqual(self.client.get("/pages").status_code, 403)
        self.assertEqual(
            self.client.post(
                "/pages",
                json={
                    "code": "blocked",
                    "name": "Bloqueada",
                    "path": "/blocked",
                    "icon": "table",
                    "component_key": "tables",
                    "scope": "branch",
                },
            ).status_code,
            403,
        )

    def test_me_returns_only_active_pages_for_the_authenticated_role_and_scope(self):
        with self.session_factory() as db:
            table_page = db.get(PageModel, self.page_ids["tables"])
            table_page.is_active = False
            db.commit()

        self.use_actor("branch", "admin")
        response = self.client.get("/role-pages/me")
        self.assertEqual(response.status_code, 200)
        codes = {page["code"] for page in response.json()}
        self.assertIn("branch_dashboard", codes)
        self.assertNotIn("tables", codes)
        self.assertFalse(codes.intersection({"platform_dashboard", "companies"}))

    def test_role_options_are_scope_limited_and_keep_inactive_assigned_pages(self):
        with self.session_factory() as db:
            db.get(PageModel, self.page_ids["tables"]).is_active = False
            db.commit()

        self.use_actor("branch", "admin")
        options = self.client.get("/role-pages/admin")
        self.assertEqual(options.status_code, 200)
        rows = {page["code"]: page for page in options.json()}
        self.assertIn("tables", rows)
        self.assertFalse(rows["tables"]["is_active"])
        self.assertTrue(rows["tables"]["assigned"])
        self.assertNotIn("platform_dashboard", rows)

        self.use_actor("platform", "super_admin")
        platform_options = self.client.get("/role-pages/super_admin")
        self.assertEqual(platform_options.status_code, 200)
        self.assertTrue(
            all(page["scope"] == "platform" for page in platform_options.json())
        )

    def test_branch_admin_cannot_manage_platform_role_or_assign_other_scope(self):
        self.use_actor("branch", "admin")
        self.assertEqual(
            self.client.get("/role-pages/super_admin").status_code,
            403,
        )
        self.assertEqual(
            self.client.put(
                "/role-pages/super_admin",
                json={"page_ids": []},
            ).status_code,
            403,
        )

        original_ids = self._assigned_ids("mesero")
        wrong_scope = self.client.put(
            "/role-pages/mesero",
            json={"page_ids": [str(self.page_ids["platform_dashboard"])]},
        )
        self.assertEqual(wrong_scope.status_code, 422)
        self.assertEqual(self._assigned_ids("mesero"), original_ids)

    def test_replace_assignments_is_validated_atomic_and_modifiable(self):
        self.use_actor("branch", "admin")
        original_ids = self._assigned_ids("mesero")
        invalid_ids = self.client.put(
            "/role-pages/mesero",
            json={"page_ids": [str(uuid.uuid4())]},
        )
        self.assertEqual(invalid_ids.status_code, 404)
        self.assertEqual(self._assigned_ids("mesero"), original_ids)

        duplicate_ids = self.client.put(
            "/role-pages/mesero",
            json={
                "page_ids": [
                    str(self.page_ids["branch_dashboard"]),
                    str(self.page_ids["branch_dashboard"]),
                ]
            },
        )
        self.assertEqual(duplicate_ids.status_code, 422)
        self.assertEqual(self._assigned_ids("mesero"), original_ids)

        replacement = [
            self.page_ids["branch_dashboard"],
            self.page_ids["payments"],
        ]
        saved = self.client.put(
            "/role-pages/mesero",
            json={"page_ids": [str(page_id) for page_id in replacement]},
        )
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(set(self._assigned_ids("mesero")), set(replacement))

        cleared = self.client.put("/role-pages/mesero", json={"page_ids": []})
        self.assertEqual(cleared.status_code, 200)
        self.assertEqual(self._assigned_ids("mesero"), [])

    def test_seed_does_not_restore_admin_changes_on_later_startups(self):
        with self.session_factory() as db:
            assignment = (
                db.query(RolePageModel)
                .filter_by(
                    role_code="mesero",
                    page_id=self.page_ids["orders"],
                )
                .one()
            )
            db.delete(assignment)
            db.commit()
            seed_pages(db)
            self.assertIsNone(
                db.query(RolePageModel)
                .filter_by(
                    role_code="mesero",
                    page_id=self.page_ids["orders"],
                )
                .first()
            )

    def test_seed_never_creates_branches_page_or_assignments(self):
        with self.session_factory() as db:
            for _ in range(2):
                seed_pages(db)

            self.assertEqual(db.query(PageModel).count(), 11)
            self.assertIsNone(
                db.query(PageModel).filter_by(code="branches").first()
            )
            self.assertIsNone(
                db.query(RolePageModel)
                .join(PageModel, RolePageModel.page_id == PageModel.id)
                .filter(PageModel.code == "branches")
                .first()
            )
            assigned_codes = {
                page.code
                for page in (
                    db.query(PageModel)
                    .join(RolePageModel, RolePageModel.page_id == PageModel.id)
                    .filter(RolePageModel.role_code == "super_admin")
                    .all()
                )
            }
            self.assertIn("companies", assigned_codes)
            self.assertNotIn("branches", assigned_codes)

    def test_company_branches_endpoint_keeps_company_scope_and_page_access(self):
        with self.session_factory() as db:
            companies = [
                CompanyModel(name="Empresa A", is_active=True),
                CompanyModel(name="Empresa B", is_active=True),
            ]
            db.add_all(companies)
            db.flush()
            company_ids = [company.id for company in companies]
            db.add_all(
                [
                    BranchModel(
                        name="Sucursal A",
                        address="Dirección A",
                        company_id=company_ids[0],
                        is_active=True,
                    ),
                    BranchModel(
                        name="Sucursal B",
                        address="Dirección B",
                        company_id=company_ids[1],
                        is_active=True,
                    ),
                ]
            )
            db.commit()
            company_page_id = (
                db.query(PageModel.id)
                .filter_by(code="companies")
                .scalar()
            )

        response = self.client.get(f"/branches/byCompany/{company_ids[0]}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [branch["name"] for branch in response.json()["items"]],
            ["Sucursal A"],
        )
        self.assertEqual(
            self.client.get(
                f"/branches/byCompany/{uuid.uuid4()}"
            ).status_code,
            404,
        )

        with self.session_factory() as db:
            db.query(RolePageModel).filter_by(
                role_code="super_admin",
                page_id=company_page_id,
            ).delete()
            db.commit()

        self.assertEqual(
            self.client.get(
                f"/branches/byCompany/{company_ids[0]}"
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                f"/branches/byCompany/{uuid.uuid4()}"
            ).status_code,
            403,
        )

    def _assigned_ids(self, role_code: str) -> list[uuid.UUID]:
        with self.session_factory() as db:
            return [
                row.page_id
                for row in db.query(RolePageModel)
                .filter(RolePageModel.role_code == role_code)
                .all()
            ]


if __name__ == "__main__":
    unittest.main()
