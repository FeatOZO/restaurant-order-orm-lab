from collections.abc import Sequence

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Order, OrderItem, OrderStatus


class OrderRepository:
    """Операции с заказами в транзакции, которую открывает вызывающий код."""

    def __init__(self, session: Session):
        self.session = session

    def create(self, order: Order) -> Order:
        if not order.items:
            raise ValueError("В заказе должна быть хотя бы одна позиция.")
        self.session.add(order)
        self.session.flush()
        return order

    def get(self, order_id: int) -> Order | None:
        statement = (
            select(Order)
            .where(Order.id == order_id)
            .options(joinedload(Order.branch), selectinload(Order.items).joinedload(OrderItem.product))
        )
        return self.session.scalar(statement)

    def update_status(self, order_id: int, status: OrderStatus) -> Order | None:
        order = self.session.get(Order, order_id)
        if order is not None:
            order.status = status
            self.session.flush()
        return order

    def delete(self, order_id: int) -> bool:
        order = self.session.get(Order, order_id)
        if order is None:
            return False
        self.session.delete(order)
        self.session.flush()
        return True

    def list(self, limit: int, offset: int) -> Sequence[Order]:
        statement = (
            select(Order).options(selectinload(Order.items))
            .order_by(Order.id.desc()).limit(limit).offset(offset)
        )
        return self.session.scalars(statement).all()

    def change_status_if(self, order_id: int, expected: OrderStatus, status: OrderStatus) -> bool:
        statement = (
            update(Order).where(Order.id == order_id, Order.status == expected)
            .values(status=status).returning(Order.id)
        )
        return self.session.scalar(statement) is not None

    def delete_if_status(self, order_id: int, expected: OrderStatus) -> bool:
        statement = delete(Order).where(Order.id == order_id, Order.status == expected).returning(Order.id)
        return self.session.scalar(statement) is not None
