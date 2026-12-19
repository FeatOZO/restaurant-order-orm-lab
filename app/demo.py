from sqlalchemy.orm import Session

from app.db import make_engine
from app.models import Branch, Fulfillment, Order, OrderItem, OrderStatus, Product
from app.repositories import OrderRepository


def main() -> None:
    engine = make_engine()
    try:
        with Session(engine) as session:
            repo = OrderRepository(session)
            product = Product(name="Учебный ролл", price_kopecks=32_000)
            order = Order(
                branch=Branch(name="Филиал «Пример»"), fulfillment=Fulfillment.PICKUP,
                items=[OrderItem(product=product, quantity=2, unit_price_kopecks=product.price_kopecks)],
            )
            order_id = repo.create(order).id
            print(f"Create: #{order_id}")
            saved = repo.get(order_id)
            print(f"Read: {saved.branch.name}, сумма товаров {saved.subtotal_kopecks} коп.")
            updated = repo.update_status(order_id, OrderStatus.CONFIRMED)
            print(f"Update: {updated.status.value}")
            print(f"Delete: {repo.delete(order_id)}")
            session.rollback()
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
