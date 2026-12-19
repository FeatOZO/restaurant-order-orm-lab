from sqlalchemy import select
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
