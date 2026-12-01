from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.infrastructure.models.page_model import PageModel
from app.infrastructure.models.role_model import RoleModel
from app.infrastructure.models.role_page_model import RolePageModel


INITIAL_PAGES = (
    {
        "code": "platform_dashboard",
        "name": "Dashboard",
        "path": "/platform/dashboard",
        "component_key": "platform_dashboard",
        "icon": "laptop",
        "scope": "platform",
        "sort_order": 10,
    },
    {
        "code": "companies",
        "name": "Empresas",
        "path": "/platform/companies",
        "component_key": "companies",
        "icon": "building",
        "scope": "platform",
        "sort_order": 20,
    },
    {
        "code": "platform_users",
        "name": "Usuarios",
        "path": "/platform/users",
        "component_key": "users",
        "icon": "user",
        "scope": "platform",
        "sort_order": 40,
    },
    {
        "code": "branch_dashboard",
        "name": "Dashboard",
        "path": "/dashboard",
        "component_key": "branch_dashboard",
        "icon": "laptop",
        "scope": "branch",
        "sort_order": 10,
    },
    {
        "code": "tables",
        "name": "Mesas",
        "path": "/tables",
        "component_key": "tables",
        "icon": "table",
        "scope": "branch",
        "sort_order": 20,
    },
    {
        "code": "categories",
        "name": "Categorías",
        "path": "/categories",
        "component_key": "categories",
        "icon": "tags",
        "scope": "branch",
        "sort_order": 30,
    },
    {
        "code": "products",
        "name": "Productos",
        "path": "/products",
        "component_key": "products",
        "icon": "newspaper",
        "scope": "branch",
        "sort_order": 40,
    },
    {
        "code": "menu",
        "name": "Menú del día",
        "path": "/menu",
        "component_key": "menu",
        "icon": "book",
        "scope": "branch",
        "sort_order": 50,
    },
    {
        "code": "orders",
        "name": "Órdenes",
        "path": "/orders",
        "component_key": "orders",
        "icon": "cart",
        "scope": "branch",
        "sort_order": 60,
    },
    {
        "code": "payments",
        "name": "Pagos",
        "path": "/payments",
        "component_key": "payments",
        "icon": "cash_register",
        "scope": "branch",
        "sort_order": 70,
    },
    {
        "code": "branch_users",
        "name": "Usuarios",
        "path": "/users",
        "component_key": "users",
        "icon": "user",
        "scope": "branch",
        "sort_order": 80,
    },
)

INITIAL_ASSIGNMENTS = {
    "super_admin": (
        "platform_dashboard",
        "companies",
        "platform_users",
    ),
    "admin": (
        "branch_dashboard",
        "tables",
        "categories",
        "products",
        "menu",
        "orders",
        "payments",
        "branch_users",
    ),
    "mesero": ("branch_dashboard", "tables", "orders"),
    "cajero": ("branch_dashboard", "tables", "orders", "payments"),
    "cocina": ("branch_dashboard", "menu", "orders"),
    "bartender": ("branch_dashboard", "orders"),
}


def seed_pages(db: Session | None = None) -> None:
    owns_session = db is None
    session = db or SessionLocal()
    try:
        # Treat the first catalog creation as the one-time default seed. Later
        # admin changes, including removed role assignments, must remain intact.
        if session.query(PageModel.id).first():
            return

        pages_by_code: dict[str, PageModel] = {}
        for values in INITIAL_PAGES:
            page = PageModel(**values)
            session.add(page)
            pages_by_code[page.code] = page
        session.flush()

        roles = {
            role.code: role
            for role in session.query(RoleModel)
            .filter(
                RoleModel.code.in_(INITIAL_ASSIGNMENTS),
                RoleModel.is_deleted.is_(False),
            )
            .all()
        }
        missing_roles = set(INITIAL_ASSIGNMENTS) - roles.keys()
        if missing_roles:
            raise RuntimeError(
                "No se pudieron sembrar las páginas; faltan roles: "
                + ", ".join(sorted(missing_roles))
            )

        for role_code, page_codes in INITIAL_ASSIGNMENTS.items():
            session.add_all(
                RolePageModel(
                    role_code=role_code,
                    page_id=pages_by_code[page_code].id,
                )
                for page_code in page_codes
            )

        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        if owns_session:
            session.close()
