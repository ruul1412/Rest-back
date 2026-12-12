from __future__ import annotations

from sqlalchemy.orm import Session

from app.infrastructure.repositories.product_role_assignment_repository import (
    ProductRoleAssignmentRepository,
)
from app.infrastructure.repositories.order_repository import  OrderRepository
from app.infrastructure.repositories.category_repository import  CategoryRepository
from app.infrastructure.repositories.product_repository import  ProductRepository
from app.infrastructure.repositories.product_type_repository import  ProductTypeRepository
from app.infrastructure.repositories.order_group_repository import OrderGroupRepository
from app.infrastructure.repositories.payment_repository import PaymentRepository
from app.infrastructure.repositories.permission_repository import PermissionRepository
from app.infrastructure.repositories.table_repository import TableRepository
from app.infrastructure.repositories.user_repository import UserRepository
from app.infrastructure.repositories.company_repository import CompanyRepository
from app.infrastructure.repositories.branch_repository import BranchRepository
from app.infrastructure.repositories.page_repository import PageRepository, RolePageRepository
from app.infrastructure.repositories.menu_day_repository import (
    MenuDayRepository,
)

from app.infrastructure.repositories.menu_slot_repository import (
    MenuSlotRepository,
)

from app.infrastructure.repositories.menu_entry_repository import (
    MenuEntryRepository,
)

class UnitOfWork:
    """Coordina varios repos sobre la misma sesión SQLAlchemy."""

    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)
        self.permissions = PermissionRepository(db)
        self.categories = CategoryRepository(db)
        self.products = ProductRepository(db)
        self.product_types = ProductTypeRepository(db)
        self.product_role_assignments = ProductRoleAssignmentRepository(db)
        self.tables = TableRepository(db)

        self.menu_days = MenuDayRepository(db)
        self.menu_slots = MenuSlotRepository(db)
        self.menu_entries = MenuEntryRepository(db)

        self.orders = OrderRepository(db)
        self.order_groups = OrderGroupRepository(db)
        self.payments = PaymentRepository(db)
        self.companies = CompanyRepository(db)
        self.branches = BranchRepository(db)
        self.pages = PageRepository(db)
        self.role_pages = RolePageRepository(db)
    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            self.rollback()
        else:
            self.commit()
        self.close()
        return False
