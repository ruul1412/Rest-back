
from uuid import UUID

from fastapi import HTTPException

from app.interfaces.schemas.table_schema import (
    TableCreateRequest,
    TableUpdateRequest,
    TableStatusRequest,
    TableResponse,
)

from app.infrastructure.repositories.table_repository import TableRepository

from app.core.pagination import (
    build_paginated_response,
    normalize_pagination,
)


def _resp(e) -> TableResponse:
    return TableResponse(
        id=e.id,
        number=e.number,
        capacity=e.capacity,
        status=e.status,
        description=e.description
    )


# --------------------------------------------------
# LISTAR MESAS POR DESCRIPCIÓN
# --------------------------------------------------

class ListTablesDescripUseCase:

    def __init__(self, repo: TableRepository):
        self._repo = repo

    def execute(
        self,
        branch_id: UUID,
        page: int = 1,
        page_size: int | None = None,
        description: str | None = None
    ) -> dict:

        page, page_size, skip = normalize_pagination(page, page_size)

        items = [
            _resp(e)
            for e in self._repo.get_all_descrip(
                branch_id=branch_id,
                skip=skip,
                limit=page_size,
                description=description
            )
        ]

        total = self._repo.count(branch_id)

        return build_paginated_response(
            items, total, page, page_size
        )


# --------------------------------------------------
# LISTAR MESAS
# --------------------------------------------------

class ListTablesUseCase:

    def __init__(self, repo: TableRepository):
        self._repo = repo

    def execute(
        self,
        branch_id: UUID,
        page: int = 1,
        page_size: int | None = None
    ) -> dict:

        page, page_size, skip = normalize_pagination(page, page_size)

        items = [
            _resp(e)
            for e in self._repo.get_all(
                branch_id=branch_id,
                skip=skip,
                limit=page_size
            )
        ]

        total = self._repo.count(branch_id)

        return build_paginated_response(
            items, total, page, page_size
        )


# --------------------------------------------------
# CREAR MESA
# --------------------------------------------------

class CreateTableUseCase:

    def __init__(self, repo: TableRepository):
        self._repo = repo

    def execute(
        self,
        data: TableCreateRequest,
        branch_id: UUID
    ) -> TableResponse:

        if self._repo.number_exists(
            data.number,
            branch_id
        ):
            raise HTTPException(
                status_code=400,
                detail=f"Ya existe la mesa número {data.number}"
            )

        entity = self._repo.create(
            number=data.number,
            capacity=data.capacity,
            branch_id=branch_id,
            description=data.description
        )

        return _resp(entity)


# --------------------------------------------------
# ACTUALIZAR MESA
# --------------------------------------------------

class UpdateTableUseCase:

    def __init__(self, repo: TableRepository):
        self._repo = repo

    def execute(
        self,
        table_id: UUID,
        data: TableUpdateRequest,
        branch_id: UUID
    ) -> TableResponse:

        # Verificar que la mesa pertenezca a la sucursal.
        current = self._repo.get_by_id(
            table_id,
            branch_id
        )

        if not current:
            raise HTTPException(
                status_code=404,
                detail="Mesa no encontrada"
            )

        if (
            data.number is not None
            and self._repo.number_exists(
                data.number,
                branch_id,
                exclude_id=table_id
            )
        ):
            raise HTTPException(
                status_code=400,
                detail=f"Ya existe la mesa número {data.number}"
            )

        entity = self._repo.update(
            table_id,
            branch_id,
            number=data.number,
            capacity=data.capacity,
            description=data.description
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Mesa no encontrada"
            )

        return _resp(entity)


# --------------------------------------------------
# ACTUALIZAR ESTADO
# --------------------------------------------------

class UpdateTableStatusUseCase:

    def __init__(self, repo: TableRepository):
        self._repo = repo

    def execute(
        self,
        table_id: UUID,
        data: TableStatusRequest,
        branch_id: UUID
    ) -> TableResponse:

        entity = self._repo.update_status(
            table_id,
            branch_id,
            data.status
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Mesa no encontrada"
            )

        return _resp(entity)


# --------------------------------------------------
# ELIMINAR MESA
# --------------------------------------------------

class DeleteTableUseCase:

    def __init__(self, repo: TableRepository):
        self._repo = repo

    def execute(
        self,
        table_id: UUID,
        branch_id: UUID
    ) -> dict:

        table = self._repo.get_by_id(
            table_id,
            branch_id
        )

        if not table:
            raise HTTPException(
                status_code=404,
                detail="Mesa no encontrada"
            )

        # Solo se pueden eliminar mesas libres.
        if table.status != "libre":
            raise HTTPException(
                status_code=400,
                detail="Solo se pueden eliminar mesas libres"
            )

        if not self._repo.delete(table_id, branch_id):
            raise HTTPException(
                status_code=404,
                detail="Mesa no encontrada"
            )

        return {"detail": "Mesa eliminada"}
