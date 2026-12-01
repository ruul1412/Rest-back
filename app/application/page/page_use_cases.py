from uuid import UUID

from fastapi import HTTPException

from app.domain.page.page_constants import ROLE_SCOPE_BY_CODE
from app.infrastructure.models.page_model import PageModel
from app.infrastructure.repositories.page_repository import PageRepository, RolePageRepository
from app.interfaces.schemas.page_schema import (
    PageCreateRequest,
    PageResponse,
    PageUpdateRequest,
    RolePagesReplaceRequest,
)


def _paths_collide(first: str, second: str) -> bool:
    first_segments = first.strip("/").split("/") if first != "/" else []
    second_segments = second.strip("/").split("/") if second != "/" else []
    if len(first_segments) != len(second_segments):
        return False
    return all(
        first_segment == second_segment
        or first_segment.startswith(":")
        or second_segment.startswith(":")
        for first_segment, second_segment in zip(first_segments, second_segments)
    )


class PageCatalogUseCase:
    def __init__(self, pages: PageRepository):
        self._pages = pages

    def list(self) -> list[PageModel]:
        return self._pages.get_all()

    def get(self, page_id: UUID) -> PageModel:
        page = self._pages.get_by_id(page_id)
        if not page:
            raise HTTPException(status_code=404, detail="Página no encontrada")
        return page

    def create(self, data: PageCreateRequest) -> PageModel:
        self._validate_unique(data)
        return self._pages.create(data.model_dump())

    def update(self, page_id: UUID, data: PageUpdateRequest) -> PageModel:
        page = self.get(page_id)
        if (
            page.scope != data.scope
            and self._pages.has_role_assignments(page_id)
        ):
            raise HTTPException(
                status_code=409,
                detail="No se puede cambiar el ámbito de una página mientras esté asignada a roles",
            )
        self._validate_unique(data, exclude_id=page_id)
        return self._pages.update(page, data.model_dump())

    def delete(self, page_id: UUID) -> dict[str, str]:
        page = self.get(page_id)
        if self._pages.has_role_assignments(page_id):
            raise HTTPException(
                status_code=409,
                detail="No se puede eliminar la página mientras esté asignada a uno o más roles",
            )
        self._pages.delete(page)
        return {"detail": "Página eliminada correctamente"}

    def _validate_unique(
        self,
        data: PageCreateRequest | PageUpdateRequest,
        exclude_id: UUID | None = None,
    ) -> None:
        if self._pages.code_exists(data.code, exclude_id=exclude_id):
            raise HTTPException(
                status_code=409,
                detail=f"Ya existe una página con el código '{data.code}'",
            )

        for page_id, existing_path in self._pages.get_paths():
            if page_id != exclude_id and _paths_collide(data.path, existing_path):
                raise HTTPException(
                    status_code=409,
                    detail=f"La ruta '{data.path}' colisiona con otra página",
                )


class RolePagesUseCase:
    def __init__(
        self,
        role_pages: RolePageRepository,
    ):
        self._role_pages = role_pages

    def for_current_user(self, context: dict) -> list[PageModel]:
        payload = context["payload"]
        scope = payload.get("scope")
        role_code = payload.get("role_code")
        if not isinstance(role_code, str) or ROLE_SCOPE_BY_CODE.get(role_code) != scope:
            raise HTTPException(
                status_code=403,
                detail="El rol no corresponde al ámbito de la sesión",
            )
        return self._role_pages.get_active_assigned_pages(role_code, scope)

    def assignment_options(self, role_code: str, context: dict) -> list[dict]:
        scope = self._authorize_target_role(role_code, context)
        return [
            {
                **PageResponse.model_validate(page).model_dump(),
                "assigned": assigned,
            }
            for page, assigned in self._role_pages.get_assignment_options(
                role_code,
                scope,
            )
        ]

    def replace_assignments(
        self,
        role_code: str,
        data: RolePagesReplaceRequest,
        context: dict,
    ) -> dict:
        scope = self._authorize_target_role(role_code, context)
        pages = self._role_pages.get_pages_by_ids(data.page_ids)

        if len(pages) != len(data.page_ids):
            raise HTTPException(
                status_code=404,
                detail="Una o más páginas no existen",
            )
        if any(page.scope != scope for page in pages):
            raise HTTPException(
                status_code=422,
                detail=f"El rol '{role_code}' solo puede recibir páginas del ámbito '{scope}'",
            )

        self._role_pages.replace_assignments(role_code, data.page_ids)
        return {
            "detail": "Asignaciones de páginas actualizadas correctamente",
            "role_code": role_code,
            "page_ids": data.page_ids,
        }

    def _authorize_target_role(self, role_code: str, context: dict) -> str:
        payload = context["payload"]
        actor_scope = payload.get("scope")
        actor_role_code = payload.get("role_code")

        if actor_scope == "platform" and actor_role_code == "super_admin":
            pass
        elif actor_scope == "branch" and actor_role_code == "admin":
            if ROLE_SCOPE_BY_CODE.get(role_code) != "branch":
                raise HTTPException(
                    status_code=403,
                    detail="Un administrador de sucursal solo puede gestionar roles de sucursal",
                )
        else:
            raise HTTPException(
                status_code=403,
                detail="No autorizado para gestionar asignaciones de páginas",
            )

        if not self._role_pages.role_exists(role_code):
            raise HTTPException(status_code=404, detail="Rol no encontrado")

        target_scope = ROLE_SCOPE_BY_CODE.get(role_code)
        if target_scope is None:
            raise HTTPException(
                status_code=409,
                detail="El rol no tiene un ámbito de páginas configurado",
            )
        return target_scope
