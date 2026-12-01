PAGE_COMPONENT_KEYS = (
    "branch_dashboard",
    "platform_dashboard",
    "tables",
    "categories",
    "products",
    "menu",
    "orders",
    "payments",
    "companies",
    "users",
)

PAGE_ICON_KEYS = (
    "laptop",
    "table",
    "newspaper",
    "user",
    "book",
    "cart",
    "chart",
    "cash_register",
    "tags",
    "building",
)

PAGE_SCOPES = ("platform", "branch")

ROLE_SCOPE_BY_CODE = {
    "super_admin": "platform",
    "admin": "branch",
    "mesero": "branch",
    "cajero": "branch",
    "cocina": "branch",
    "bartender": "branch",
}
