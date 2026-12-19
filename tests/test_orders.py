import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Branch, Fulfillment, Order, OrderItem, OrderStatus, Product
from app.repositories import OrderRepository


def sample_order(fulfillment=Fulfillment.DELIVERY, address="Владимир, ул. Примерная, 14"):
    product = Product(name="Учебный удон", price_kopecks=45_000)
    return Order(
        branch=Branch(name="Филиал «Пример»"), fulfillment=fulfillment, address=address,
        items=[OrderItem(product=product, quantity=2, unit_price_kopecks=product.price_kopecks)],
    )


def test_order_crud_persists_between_sessions(engine):
    with Session(engine) as session, session.begin():
        created = OrderRepository(session).create(sample_order())
        assert created.status == OrderStatus.NEW
        order_id = created.id

    with Session(engine) as session, session.begin():
        repo = OrderRepository(session)
        saved = repo.get(order_id)
        assert saved.address == "Владимир, ул. Примерная, 14"
        assert saved.branch.name == "Филиал «Пример»"
        assert saved.items[0].product.name == "Учебный удон"
        assert saved.subtotal_kopecks == 90_000
        assert repo.update_status(order_id, OrderStatus.CONFIRMED).status == OrderStatus.CONFIRMED

    with Session(engine) as session, session.begin():
        repo = OrderRepository(session)
        assert repo.get(order_id).status == OrderStatus.CONFIRMED
        assert repo.delete(order_id)

    with Session(engine) as session:
        repo = OrderRepository(session)
        assert repo.get(order_id) is None
        assert session.scalar(select(func.count()).select_from(OrderItem)) == 0
        assert session.scalar(select(func.count()).select_from(Product)) == 1
        assert session.scalar(select(func.count()).select_from(Branch)) == 1


def test_missing_order(session):
    repo = OrderRepository(session)
    assert repo.get(123) is None
    assert repo.update_status(123, OrderStatus.CANCELLED) is None
    assert repo.delete(123) is False


def test_create_rejects_empty_order(session):
    order = sample_order()
    order.items.clear()
    with pytest.raises(ValueError, match="хотя бы одна позиция"):
        OrderRepository(session).create(order)


def test_pickup_and_recorded_price(session):
    repo = OrderRepository(session)
    order = repo.create(sample_order(Fulfillment.PICKUP, None))
    order_id = order.id
    order.items[0].product.price_kopecks = 50_000
    session.commit()

    saved = repo.get(order_id)
    assert saved.fulfillment == Fulfillment.PICKUP
    assert saved.address is None
    assert saved.items[0].product.price_kopecks == 50_000
    assert saved.subtotal_kopecks == 90_000


@pytest.mark.parametrize(("fulfillment", "address"), [
    (Fulfillment.DELIVERY, None),
    (Fulfillment.DELIVERY, " "),
    (Fulfillment.PICKUP, "ул. Примерная, 14"),
])
def test_database_checks_delivery_address(session, fulfillment, address):
    with pytest.raises(IntegrityError, match="ck_order_fulfillment_address"), session.begin():
        OrderRepository(session).create(sample_order(fulfillment, address))


@pytest.mark.parametrize(("attribute", "value", "constraint"), [
    ("quantity", 0, "ck_order_item_quantity"),
    ("unit_price_kopecks", -1, "ck_order_item_price"),
])
def test_invalid_item_rolls_back_order_and_catalog(session, attribute, value, constraint):
    order = sample_order()
    setattr(order.items[0], attribute, value)
    with pytest.raises(IntegrityError, match=constraint), session.begin():
        OrderRepository(session).create(order)

    for model in (Order, OrderItem, Branch, Product):
        assert session.scalar(select(func.count()).select_from(model)) == 0


def test_product_occurs_once_in_order(session):
    order = sample_order()
    order.items.append(OrderItem(product=order.items[0].product, quantity=1, unit_price_kopecks=45_000))
    with pytest.raises(IntegrityError, match="UNIQUE"), session.begin():
        OrderRepository(session).create(order)


def test_foreign_keys_restrict_catalog_deletion_and_cascade_items(session):
    order = OrderRepository(session).create(sample_order())
    branch_id, product_id = order.branch_id, order.items[0].product_id
    order_id = order.id
    session.commit()

    for model, record_id in ((Branch, branch_id), (Product, product_id)):
        with pytest.raises(IntegrityError, match="FOREIGN KEY"), session.begin():
            session.execute(delete(model).where(model.id == record_id))

    # Core DELETE обходит каскад ORM и проверяет действие ограничения SQLite.
    with session.begin():
        session.execute(delete(Order).where(Order.id == order_id))
    assert session.scalar(select(func.count()).select_from(OrderItem)) == 0
