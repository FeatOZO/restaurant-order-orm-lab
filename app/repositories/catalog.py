from collections.abc import Collection, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Branch, Product


class CatalogRepository:
    def __init__(self, session: Session):
        self.session = session

    def branch_exists(self, branch_id: int) -> bool:
        return self.session.get(Branch, branch_id) is not None

    def products_by_id(self, ids: Collection[int]) -> dict[int, Product]:
        statement = select(Product).where(Product.id.in_(ids))
        return {product.id: product for product in self.session.scalars(statement)}

    def branches(self) -> Sequence[Branch]:
        return self.session.scalars(select(Branch).order_by(Branch.id)).all()

    def products(self) -> Sequence[Product]:
        return self.session.scalars(select(Product).order_by(Product.id)).all()
