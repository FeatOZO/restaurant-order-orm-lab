from sqlalchemy.orm import Session

from app.models import Fulfillment, Order, OrderItem, OrderStatus
from app.repositories import OrderRepository
from app.repositories.catalog import CatalogRepository
from app.schemas.orders import BranchOut, OrderCreate, OrderOut, ProductOut
from app.services.errors import InvalidOrder, NotFound, OrderConflict

TRANSITIONS = {
    OrderStatus.NEW: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.COMPLETED, OrderStatus.CANCELLED},
    OrderStatus.COMPLETED: set(),
    OrderStatus.CANCELLED: set(),
}
DELETABLE = {OrderStatus.NEW, OrderStatus.CANCELLED}


class OrderService:
    def __init__(self, session: Session):
        self.session = session
        self.orders = OrderRepository(session)
        self.catalog = CatalogRepository(session)

    def create(self, data: OrderCreate) -> OrderOut:
        if data.fulfillment == Fulfillment.DELIVERY and not data.address:
            raise InvalidOrder("delivery_address_required", "Укажите адрес доставки.")
        if data.fulfillment == Fulfillment.PICKUP and data.address is not None:
            raise InvalidOrder("pickup_address_forbidden", "Для самовывоза адрес доставки не передаётся.")
        ids = {line.product_id for line in data.items}
        if len(ids) != len(data.items):
            raise InvalidOrder("duplicate_product", "Объедините одинаковые блюда в одну позицию.")
        if any(not 1 <= line.quantity <= 100 for line in data.items):
            raise InvalidOrder("invalid_quantity", "Количество блюда должно быть от 1 до 100.")

        with self.session.begin():
            if not self.catalog.branch_exists(data.branch_id):
                raise NotFound("branch_not_found", "Филиал не найден.")
            products = self.catalog.products_by_id(ids)
            if missing := ids.difference(products):
                raise NotFound("product_not_found", f"Блюда не найдены: {', '.join(map(str, sorted(missing)))}.")
            if any(not isinstance(product.price_kopecks, int) or product.price_kopecks < 0
                   for product in products.values()):
                raise OrderConflict("invalid_catalog_price", "В каталоге указана некорректная цена.")
            order = Order(
                branch_id=data.branch_id, fulfillment=data.fulfillment, address=data.address,
                items=[
                    OrderItem(product_id=line.product_id, quantity=line.quantity,
                              unit_price_kopecks=products[line.product_id].price_kopecks)
                    for line in data.items
                ],
            )
            return OrderOut.model_validate(self.orders.create(order))

    def list_orders(self, limit: int, offset: int) -> list[OrderOut]:
        return [OrderOut.model_validate(order) for order in self.orders.list(limit, offset)]

    def get(self, order_id: int) -> OrderOut:
        return OrderOut.model_validate(self._require_order(order_id))

    def change_status(self, order_id: int, status: OrderStatus) -> OrderOut:
        with self.session.begin():
            order = self._require_order(order_id)
            if status == order.status:
                return OrderOut.model_validate(order)
            if status not in TRANSITIONS[order.status]:
                raise OrderConflict("invalid_status_transition", f"Переход {order.status} → {status} недоступен.")
            if not self.orders.change_status_if(order_id, order.status, status):
                raise OrderConflict("order_changed", "Заказ изменился. Обновите данные и повторите запрос.")
            return OrderOut.model_validate(order)

    def delete(self, order_id: int) -> None:
        with self.session.begin():
            order = self._require_order(order_id)
            if order.status not in DELETABLE:
                raise OrderConflict("order_not_deletable", "Удалить можно только новый или отменённый заказ.")
            if not self.orders.delete_if_status(order_id, order.status):
                raise OrderConflict("order_changed", "Заказ изменился. Обновите данные и повторите запрос.")

    def branches(self) -> list[BranchOut]:
        return [BranchOut.model_validate(branch) for branch in self.catalog.branches()]

    def products(self) -> list[ProductOut]:
        return [ProductOut.model_validate(product) for product in self.catalog.products()]

    def _require_order(self, order_id: int) -> Order:
        order = self.orders.get(order_id)
        if order is None:
            raise NotFound("order_not_found", "Заказ не найден.")
        return order
