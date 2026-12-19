import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.dependencies import get_session
from app.main import create_app
from app.models import Branch, Product


@pytest.fixture
def api(engine):
    with Session(engine) as session, session.begin():
        session.add_all([
            Branch(id=1, name="Филиал «Пример»"),
            Product(id=1, name="Учебный ролл", price_kopecks=32_000),
            Product(id=2, name="Учебный удон", price_kopecks=45_000),
        ])

    def use_test_session():
        with Session(engine) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = use_test_session
    with TestClient(app) as client:
        yield client


def order_data(**changes):
    return {
        "branch_id": 1, "fulfillment": "delivery", "address": "Владимир, ул. Примерная, 14",
        "items": [{"product_id": 1, "quantity": 2}, {"product_id": 2, "quantity": 1}],
    } | changes


def new_order(api):
    response = api.post("/orders", json=order_data())
    assert response.status_code == 201
    return response.json()["id"]


def test_create_calculates_prices_and_persists(api, engine):
    response = api.post("/orders", json=order_data())
    assert response.status_code == 201
    order = response.json()
    assert response.headers["Location"] == f"/orders/{order['id']}"
    assert order["status"] == "new"
    assert order["subtotal_kopecks"] == 109_000
    assert [item["unit_price_kopecks"] for item in order["items"]] == [32_000, 45_000]

    with Session(engine) as session, session.begin():
        session.get(Product, 1).price_kopecks = 50_000

    saved = api.get(response.headers["Location"])
    assert saved.status_code == 200 and saved.json() == order


def test_list_returns_stable_pages(api):
    first, second = new_order(api), new_order(api)
    assert [order["id"] for order in api.get("/orders").json()] == [second, first]
    assert [order["id"] for order in api.get("/orders?limit=1&offset=1").json()] == [first]


def test_catalog_endpoints(api):
    assert api.get("/branches").json() == [{"id": 1, "name": "Филиал «Пример»"}]
    assert [product["price_kopecks"] for product in api.get("/products").json()] == [32_000, 45_000]


def test_status_transition_and_retry(api):
    order_id = new_order(api)
    path = f"/orders/{order_id}/status"
    refused = api.patch(path, json={"status": "completed"})
    assert refused.status_code == 409 and refused.json()["detail"]["code"] == "invalid_status_transition"
    for status in ("confirmed", "confirmed", "completed"):
        response = api.patch(path, json={"status": status})
        assert response.status_code == 200 and response.json()["status"] == status
    assert api.get(f"/orders/{order_id}").json()["status"] == "completed"


def test_delete_new_order_and_return_empty_response(api):
    order_id = new_order(api)
    path = f"/orders/{order_id}"
    deleted = api.delete(path)
    assert deleted.status_code == 204 and deleted.content == b""
    assert api.get(path).status_code == 404
    assert api.get("/orders").json() == []


def test_delete_confirmed_order_requires_cancellation(api):
    path = f"/orders/{new_order(api)}"
    api.patch(f"{path}/status", json={"status": "confirmed"}).raise_for_status()
    assert api.delete(path).status_code == 409
    api.patch(f"{path}/status", json={"status": "cancelled"}).raise_for_status()
    assert api.delete(path).status_code == 204


@pytest.mark.parametrize(("method", "suffix", "data"), [
    ("GET", "", {}), ("PATCH", "/status", {"json": {"status": "confirmed"}}), ("DELETE", "", {}),
])
def test_order_not_found(api, method, suffix, data):
    response = api.request(method, f"/orders/999{suffix}", **data)
    assert response.status_code == 404 and response.json()["detail"]["code"] == "order_not_found"


@pytest.mark.parametrize(("changes", "code", "error"), [
    ({"branch_id": 999}, 404, "branch_not_found"),
    ({"items": [{"product_id": 999, "quantity": 1}]}, 404, "product_not_found"),
    ({"address": "   "}, 422, "delivery_address_required"),
    ({"fulfillment": "pickup"}, 422, "pickup_address_forbidden"),
    ({"items": [{"product_id": 1, "quantity": 0}]}, 422, "invalid_quantity"),
    ({"items": [{"product_id": 1, "quantity": 101}]}, 422, "invalid_quantity"),
    ({"items": [{"product_id": 1, "quantity": 1}] * 2}, 422, "duplicate_product"),
])
def test_rules_reject_invalid_order_without_writing(api, changes, code, error):
    response = api.post("/orders", json=order_data(**changes))
    assert response.status_code == code and response.json()["detail"]["code"] == error
    assert api.get("/orders").json() == []


@pytest.mark.parametrize("changes", [
    {"items": []},
    {"items": [{"product_id": 1, "quantity": True}]},
    {"items": [{"product_id": 1, "quantity": 1, "unit_price_kopecks": 1}]},
])
def test_schema_rejects_invalid_item_shape(api, changes):
    assert api.post("/orders", json=order_data(**changes)).status_code == 422


def test_pickup_without_delivery_address(api):
    response = api.post("/orders", json=order_data(fulfillment="pickup", address=None))
    assert response.status_code == 201 and response.json()["address"] is None
