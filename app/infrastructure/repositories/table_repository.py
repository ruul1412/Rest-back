
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.infrastructure.models.table_model import TableModel
from app.domain.table.table_entity import TableEntity


def _to_entity(m: TableModel) -> TableEntity:
    return TableEntity(
        id=m.id,
        number=m.number,
        capacity=m.capacity,
        status=m.status,
        description=m.description
    )


class TableRepository:

    def __init__(self, db: Session):
        self._db = db

    # --------------------------------------------------
    # CONTAR MESAS
    # --------------------------------------------------

    def count(self, branch_id: UUID) -> int:
        return (
            self._db.query(TableModel.id)
            .filter(
                TableModel.branch_id == branch_id,
                TableModel.is_deleted == False
            )
            .count()
        )

    # --------------------------------------------------
    # LISTAR MESAS CON FILTRO POR DESCRIPCIÓN
    # --------------------------------------------------

    def get_all_descrip(
        self,
        branch_id: UUID,
        skip: int = 0,
        limit: int | None = None,
        description: str | None = None
    ) -> list[TableEntity]:

        q = self._db.query(TableModel).filter(
            TableModel.branch_id == branch_id,
            TableModel.is_deleted == False
        )

        if description and description.strip():
            q = q.filter(
                TableModel.description.ilike(
                    f"%{description.strip()}%"
                )
            )

        q = q.order_by(TableModel.number)

        if skip:
            q = q.offset(skip)

        if limit is not None:
            q = q.limit(limit)

        return [_to_entity(m) for m in q.all()]

    # --------------------------------------------------
    # LISTAR MESAS
    # --------------------------------------------------

    def get_all(
        self,
        branch_id: UUID,
        skip: int = 0,
        limit: int | None = None
    ) -> list[TableEntity]:

        q = self._db.query(TableModel).filter(
            TableModel.branch_id == branch_id,
            TableModel.is_deleted == False
        ).order_by(TableModel.number)

        if skip:
            q = q.offset(skip)

        if limit is not None:
            q = q.limit(limit)

        return [_to_entity(m) for m in q.all()]

    # --------------------------------------------------
    # OBTENER POR ID
    # --------------------------------------------------

    def get_by_id(
        self,
        table_id: UUID,
        branch_id: UUID
    ) -> Optional[TableEntity]:

        m = (
            self._db.query(TableModel)
            .filter(
                TableModel.id == table_id,
                TableModel.branch_id == branch_id,
                TableModel.is_deleted == False
            )
            .first()
        )

        return _to_entity(m) if m else None

    # --------------------------------------------------
    # VERIFICAR NÚMERO EXISTENTE
    # --------------------------------------------------

    def number_exists(
        self,
        number: int,
        branch_id: UUID,
        exclude_id: UUID = None
    ) -> bool:

        q = self._db.query(TableModel.id).filter(
            TableModel.number == number,
            TableModel.branch_id == branch_id,
            TableModel.is_deleted == False
        )

        if exclude_id:
            q = q.filter(TableModel.id != exclude_id)

        return q.first() is not None

    # --------------------------------------------------
    # CREAR MESA
    # --------------------------------------------------

    def create(
        self,
        number: int,
        capacity: int,
        branch_id: UUID,
        description: str | None = None
    ) -> TableEntity:

        m = TableModel(
            number=number,
            capacity=capacity,
            status="libre",
            description=description,
            branch_id=branch_id
        )

        self._db.add(m)
        self._db.flush()
        self._db.refresh(m)

        return _to_entity(m)

    # --------------------------------------------------
    # ACTUALIZAR MESA
    # --------------------------------------------------

    def update(
        self,
        table_id: UUID,
        branch_id: UUID,
        **fields
    ) -> Optional[TableEntity]:

        m = (
            self._db.query(TableModel)
            .filter(
                TableModel.id == table_id,
                TableModel.branch_id == branch_id,
                TableModel.is_deleted == False
            )
            .first()
        )

        if not m:
            return None

        # No permitir cambiar la sucursal desde esta operación.
        fields.pop("branch_id", None)

        allowed_fields = {"number", "capacity", "description"}

        for key, value in fields.items():
            if key in allowed_fields and value is not None:
                setattr(m, key, value)

        self._db.flush()

        return _to_entity(m)

    # --------------------------------------------------
    # ACTUALIZAR ESTADO
    # --------------------------------------------------

    def update_status(
        self,
        table_id: UUID,
        branch_id: UUID,
        status: str
    ) -> Optional[TableEntity]:

        m = (
            self._db.query(TableModel)
            .filter(
                TableModel.id == table_id,
                TableModel.branch_id == branch_id,
                TableModel.is_deleted == False
            )
            .first()
        )

        if not m:
            return None

        m.status = status

        self._db.flush()

        return _to_entity(m)

    # --------------------------------------------------
    # ELIMINACIÓN LÓGICA
    # --------------------------------------------------

    def delete(
        self,
        table_id: UUID,
        branch_id: UUID
    ) -> bool:

        m = (
            self._db.query(TableModel)
            .filter(
                TableModel.id == table_id,
                TableModel.branch_id == branch_id,
                TableModel.is_deleted == False
            )
            .first()
        )

        if not m:
            return False

        m.is_deleted = True

        self._db.flush()

        return True

    # --------------------------------------------------
    # VERIFICAR SI ESTÁ OCUPADA
    # --------------------------------------------------

    def is_occupied(
        self,
        table_id: UUID,
        branch_id: UUID
    ) -> bool:

        status = (
            self._db.query(TableModel.status)
            .filter(
                TableModel.id == table_id,
                TableModel.branch_id == branch_id,
                TableModel.is_deleted == False
            )
            .scalar()
        )

        return status == "ocupada"
