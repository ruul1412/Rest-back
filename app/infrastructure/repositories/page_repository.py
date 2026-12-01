from uuid import UUID

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.infrastructure.models.page_model import PageModel
from app.infrastructure.models.role_model import RoleModel
from app.infrastructure.models.role_page_model import RolePageModel


class PageRepository:
    def __init__(self, db: Session):
        self._db = db

    def get_all(self) -> list[PageModel]:
        return (
            self._db.query(PageModel)
            .filter(PageModel.is_deleted.is_(False))
            .order_by(PageModel.sort_order, PageModel.name, PageModel.id)
            .all()
        )

    def get_paths(self) -> list[tuple[UUID, str]]:
        return (
            self._db.query(PageModel.id, PageModel.path)
            .filter(PageModel.is_deleted.is_(False))
            .all()
        )

    def get_by_id(self, page_id: UUID) -> PageModel | None:
        return (
            self._db.query(PageModel)
            .filter(
                PageModel.id == page_id,
                PageModel.is_deleted.is_(False),
            )
            .first()
        )

    def code_exists(self, code: str, exclude_id: UUID | None = None) -> bool:
        query = self._db.query(PageModel.id).filter(
            PageModel.code == code,
            PageModel.is_deleted.is_(False),
        )
        if exclude_id is not None:
            query = query.filter(PageModel.id != exclude_id)
        return query.first() is not None

    def create(self, values: dict) -> PageModel:
        page = PageModel(**values)
        self._db.add(page)
        self._db.flush()
        self._db.refresh(page)
        return page

    def update(self, page: PageModel, values: dict) -> PageModel:
        for field, value in values.items():
            setattr(page, field, value)
        self._db.flush()
        self._db.refresh(page)
        return page

    def has_role_assignments(self, page_id: UUID) -> bool:
        return (
            self._db.query(RolePageModel.role_code)
            .filter(RolePageModel.page_id == page_id)
            .first()
            is not None
        )

    def delete(self, page: PageModel) -> None:
        self._db.delete(page)
        self._db.flush()


class RolePageRepository:
    def __init__(self, db: Session):
        self._db = db

    def role_exists(self, role_code: str) -> bool:
        return (
            self._db.query(RoleModel.id)
            .filter(
                RoleModel.code == role_code,
                RoleModel.is_deleted.is_(False),
            )
            .first()
            is not None
        )

    def get_active_assigned_pages(
        self,
        role_code: str,
        scope: str,
    ) -> list[PageModel]:
        return (
            self._db.query(PageModel)
            .join(RolePageModel, RolePageModel.page_id == PageModel.id)
            .filter(
                RolePageModel.role_code == role_code,
                PageModel.scope == scope,
                PageModel.is_active.is_(True),
                PageModel.is_deleted.is_(False),
            )
            .order_by(PageModel.sort_order, PageModel.name, PageModel.id)
            .all()
        )

    def get_assignment_options(
        self,
        role_code: str,
        scope: str,
    ) -> list[tuple[PageModel, bool]]:
        assignment_join = (
            (RolePageModel.page_id == PageModel.id)
            & (RolePageModel.role_code == role_code)
        )
        rows = (
            self._db.query(PageModel, RolePageModel.page_id)
            .outerjoin(RolePageModel, assignment_join)
            .filter(
                PageModel.scope == scope,
                PageModel.is_deleted.is_(False),
                or_(
                    PageModel.is_active.is_(True),
                    RolePageModel.page_id.is_not(None),
                ),
            )
            .order_by(PageModel.sort_order, PageModel.name, PageModel.id)
            .all()
        )
        return [(page, assigned_page_id is not None) for page, assigned_page_id in rows]

    def get_pages_by_ids(self, page_ids: list[UUID]) -> list[PageModel]:
        if not page_ids:
            return []
        return (
            self._db.query(PageModel)
            .filter(
                PageModel.id.in_(page_ids),
                PageModel.is_deleted.is_(False),
            )
            .all()
        )

    def replace_assignments(self, role_code: str, page_ids: list[UUID]) -> None:
        self._db.query(RolePageModel).filter(
            RolePageModel.role_code == role_code
        ).delete(synchronize_session=False)
        self._db.add_all(
            RolePageModel(role_code=role_code, page_id=page_id)
            for page_id in page_ids
        )
        self._db.flush()
