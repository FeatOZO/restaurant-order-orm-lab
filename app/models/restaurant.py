from enum import StrEnum

from sqlalchemy import CheckConstraint, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Fulfillment(StrEnum):
    DELIVERY = "delivery"
    PICKUP = "pickup"


class OrderStatus(StrEnum):
    NEW = "new"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


def sqlite_enum(enum_type: type[StrEnum], name: str) -> Enum:
    return Enum(enum_type, name=name, native_enum=False, create_constraint=True,
                validate_strings=True, values_callable=lambda members: [item.value for item in members])


class Branch(Base):
    __tablename__ = "branches"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    orders: Mapped[list["Order"]] = relationship(back_populates="branch", passive_deletes="all")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("price_kopecks >= 0", name="ck_product_price"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    price_kopecks: Mapped[int]
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="product",
                                                         passive_deletes="all")


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "(fulfillment = 'delivery' AND address IS NOT NULL AND length(trim(address)) > 0) "
            "OR (fulfillment = 'pickup' AND address IS NULL)",
            name="ck_order_fulfillment_address",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"), index=True)
    fulfillment: Mapped[Fulfillment] = mapped_column(sqlite_enum(Fulfillment, "ck_order_fulfillment"))
    status: Mapped[OrderStatus] = mapped_column(
        sqlite_enum(OrderStatus, "ck_order_status"), default=OrderStatus.NEW, server_default="new"
    )
    address: Mapped[str | None] = mapped_column(String(250))
    branch: Mapped[Branch] = relationship(back_populates="orders")
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", passive_deletes=True,
        order_by="OrderItem.id",
    )

    @property
    def subtotal_kopecks(self) -> int:
        return sum(item.quantity * item.unit_price_kopecks for item in self.items)


class OrderItem(Base):
    __tablename__ = "order_items"
    __table_args__ = (
        UniqueConstraint("order_id", "product_id", name="uq_order_item_product"),
        CheckConstraint("quantity > 0", name="ck_order_item_quantity"),
        CheckConstraint("unit_price_kopecks >= 0", name="ck_order_item_price"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    quantity: Mapped[int]
    unit_price_kopecks: Mapped[int]
    order: Mapped[Order] = relationship(back_populates="items")
    product: Mapped[Product] = relationship(back_populates="order_items")
