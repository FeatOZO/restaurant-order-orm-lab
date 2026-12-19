from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.models import Fulfillment, OrderStatus

Identifier = Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]


class InputSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class OrderLineIn(InputSchema):
    product_id: Identifier
    quantity: Annotated[int, Field(strict=True)]


class OrderCreate(InputSchema):
    branch_id: Identifier
    fulfillment: Fulfillment
    address: Annotated[str, Field(max_length=250)] | None = None
    items: Annotated[list[OrderLineIn], Field(min_length=1, max_length=50)]


class StatusChange(InputSchema):
    status: OrderStatus


class BranchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class ProductOut(BranchOut):
    price_kopecks: int


class OrderLineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    quantity: int
    unit_price_kopecks: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    fulfillment: Fulfillment
    address: str | None
    status: OrderStatus
    subtotal_kopecks: int
    items: list[OrderLineOut]


class ErrorDetail(BaseModel):
    code: str
    message: str


class DomainErrorOut(BaseModel):
    detail: ErrorDetail
