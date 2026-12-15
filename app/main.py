
import json

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.infrastructure.models import *

# --------------------------------------------------
# RUTAS
# --------------------------------------------------

from app.interfaces.routes.auth_routes import router as auth_routes
from app.interfaces.routes.user_routes import router as user_routes
from app.interfaces.routes.table_routes import router as table_routes
from app.interfaces.routes.menu_routes import router as menu_routes
from app.interfaces.routes.payment_routes import router as payment_routes
from app.interfaces.routes.company_routes import router as company_routes
from app.interfaces.routes.branch_routes import router as branch_routes
from app.interfaces.routes.page_routes import router as page_routes
from app.interfaces.routes.role_page_routes import router as role_page_routes

from app.interfaces.routes.product_component_routes import (
    router as product_component_routes
)

from app.interfaces.routes.orden_routes import router as order_routes
from app.interfaces.routes.report_routes import router as report_routes
from app.interfaces.routes.category_routes import router as category_routes
from app.interfaces.routes.product_type_routes import router as product_type_routes
from app.interfaces.routes.product_routes import router as product_routes
from app.interfaces.routes.product_variant_routes import (
    router as product_variant_routes
)

# --------------------------------------------------
# SEEDS
# --------------------------------------------------

from app.infrastructure.db.seed_roles import seed_roles
from app.infrastructure.db.seed_super_admin import seed_super_admin
from app.infrastructure.db.seed_pages import seed_pages
from app.infrastructure.db.product_type_seed import seed_product_types


# --------------------------------------------------
# LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app):

    seed_roles()
    seed_super_admin()
    seed_product_types()

    seed_pages()

    yield


app = FastAPI(
    title=settings.APP_NAME,
    lifespan=lifespan
)


# --------------------------------------------------
# RESPUESTAS ESTANDARIZADAS
# --------------------------------------------------

def get_route_success_message(request):

    endpoint = request.scope.get("endpoint")
    custom_message = getattr(endpoint, "response_message", None)

    if custom_message:
        return custom_message

    if request.url.path == "/":
        return "API Restaurante funcionando 🚀"

    return "Operación exitosa"


def should_skip_standardization(request) -> bool:

    path = request.url.path
    if request.method == "GET" and path.startswith("/payments/groups/"):
        return True

    if path in {
        "/openapi.json",
        "/docs",
        "/redoc",
        "/docs/oauth2-redirect"
    }:
        return True


    if path in {
        "/openapi.json",
        "/docs",
        "/redoc",
        "/docs/oauth2-redirect"
    }:
        return True

    if path.startswith("/docs") or path.startswith("/redoc"):
        return True

    return False


@app.middleware("http")
async def standardize_api_response(request, call_next):

    if should_skip_standardization(request):
        return await call_next(request)

    response = await call_next(request)

    content_type = response.headers.get("content-type", "")

    if "application/json" not in content_type:
        return response

    try:
        body = b""

        async for chunk in response.body_iterator:
            body += chunk

    except Exception:
        return response

    if not body:
        return response

    try:
        payload = json.loads(body)

    except json.JSONDecodeError:
        return response

    if isinstance(payload, dict) and all(
        key in payload
        for key in ["success", "message", "data", "errors", "total"]
    ):
        return response

    is_success = response.status_code < 400
    route_message = get_route_success_message(request)

    if isinstance(payload, dict):

        if "items" in payload and "total" in payload:

            message = (
                route_message
                if is_success
                else (payload.get("message") or "Error en la operación")
            )

            data = payload.get("items", [])
            errors = [] if is_success else [message]

            total = payload.get(
                "total",
                len(data) if isinstance(data, list) else 0
            )

            success = is_success

        elif payload.get("detail") is not None:

            message = payload["detail"]
            data = []
            errors = [message]
            total = 0
            success = False

        else:

            message = (
                route_message
                if is_success
                else (payload.get("message") or "Error en la operación")
            )

            data = {
                k: v
                for k, v in payload.items()
                if k not in {
                    "message",
                    "success",
                    "errors",
                    "total"
                }
            }

            errors = [] if is_success else [message]
            total = payload.get("total", 0)
            success = is_success

    elif isinstance(payload, list):

        message = (
            route_message
            if is_success
            else "Error en la operación"
        )

        data = payload
        errors = [] if is_success else [message]
        total = len(payload)
        success = is_success

    elif payload is None:

        message = (
            route_message
            if is_success
            else "Error en la operación"
        )

        data = []
        errors = [] if is_success else [message]
        total = 0
        success = is_success

    else:

        message = (
            route_message
            if is_success
            else "Error en la operación"
        )

        data = payload
        errors = [] if is_success else [message]
        total = 0
        success = is_success

    wrapped = {
        "success": success,
        "message": message,
        "data": data,
        "errors": errors,
        "total": total,
    }

    headers = {
        k: v
        for k, v in response.headers.items()
        if k.lower() not in {
            "content-length",
            "transfer-encoding"
        }
    }

    return JSONResponse(
        content=wrapped,
        status_code=response.status_code,
        headers=headers,
    )


# --------------------------------------------------
# CORS
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# REGISTRO DE RUTAS
# --------------------------------------------------

app.include_router(auth_routes)
app.include_router(user_routes)

app.include_router(category_routes)
app.include_router(product_type_routes)
app.include_router(product_routes)
app.include_router(product_variant_routes)
app.include_router(product_component_routes)

app.include_router(table_routes)
app.include_router(menu_routes)
app.include_router(order_routes)
app.include_router(payment_routes)
app.include_router(report_routes)
app.include_router(company_routes)
app.include_router(branch_routes)

app.include_router(page_routes)
app.include_router(role_page_routes)


# --------------------------------------------------
# RUTA PRINCIPAL
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "API Restaurante funcionando 🚀"
    }
