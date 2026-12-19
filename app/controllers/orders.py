from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies import get_order_service
from app.schemas.orders import BranchOut, DomainErrorOut, OrderCreate, OrderOut, ProductOut, StatusChange
from app.services.orders import OrderService

router = APIRouter()
OrderId = Annotated[int, Path(gt=0, le=2**63 - 1)]
Service = Annotated[OrderService, Depends(get_order_service)]
NOT_FOUND = {404: {"model": DomainErrorOut, "description": "Сущность не найдена"}}
CONFLICT = {409: {"model": DomainErrorOut, "description": "Операция конфликтует с состоянием заказа или каталога"}}


@router.post("/orders", status_code=status.HTTP_201_CREATED, tags=["Заказы"], responses=NOT_FOUND | CONFLICT)
def create_order(data: OrderCreate, service: Service, response: Response) -> OrderOut:
    order = service.create(data)
    response.headers["Location"] = f"/orders/{order.id}"
    return order


@router.get("/orders", tags=["Заказы"])
def list_orders(service: Service, limit: Annotated[int, Query(ge=1, le=100)] = 20,
                offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0) -> list[OrderOut]:
    return service.list_orders(limit, offset)


@router.get("/orders/{order_id}", tags=["Заказы"], responses=NOT_FOUND)
def read_order(order_id: OrderId, service: Service) -> OrderOut:
    return service.get(order_id)


@router.patch("/orders/{order_id}/status", tags=["Заказы"], responses=NOT_FOUND | CONFLICT)
def change_order_status(order_id: OrderId, data: StatusChange, service: Service) -> OrderOut:
    return service.change_status(order_id, data.status)


@router.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Заказы"],
               responses=NOT_FOUND | CONFLICT)
def delete_order(order_id: OrderId, service: Service) -> Response:
    service.delete(order_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/branches", tags=["Справочники"])
def list_branches(service: Service) -> list[BranchOut]:
    return service.branches()


@router.get("/products", tags=["Справочники"])
def list_products(service: Service) -> list[ProductOut]:
    return service.products()
