"""Создать таблицы филиалов, блюд, заказов и позиций заказа."""

from alembic import op
import sqlalchemy as sa

revision = "0001_restaurant"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "branches",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
    )
    op.create_table(
        "products",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(120), nullable=False, unique=True),
        sa.Column("price_kopecks", sa.Integer, nullable=False),
        sa.CheckConstraint("price_kopecks >= 0", name="ck_product_price"),
    )
    op.create_table(
        "orders",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("branch_id", sa.Integer, sa.ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("fulfillment", sa.Enum("delivery", "pickup", name="ck_order_fulfillment",
                                         native_enum=False, create_constraint=True), nullable=False),
        sa.Column("status", sa.Enum("new", "confirmed", "completed", "cancelled",
                                    name="ck_order_status", native_enum=False, create_constraint=True),
                  nullable=False, server_default="new"),
        sa.Column("address", sa.String(250)),
        sa.CheckConstraint(
            "(fulfillment = 'delivery' AND address IS NOT NULL AND length(trim(address)) > 0) "
            "OR (fulfillment = 'pickup' AND address IS NULL)",
            name="ck_order_fulfillment_address",
        ),
    )
    op.create_index("ix_orders_branch_id", "orders", ["branch_id"])
    op.create_table(
        "order_items",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("order_id", sa.Integer, sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", sa.Integer, sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity", sa.Integer, nullable=False),
        sa.Column("unit_price_kopecks", sa.Integer, nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_order_item_quantity"),
        sa.CheckConstraint("unit_price_kopecks >= 0", name="ck_order_item_price"),
        sa.UniqueConstraint("order_id", "product_id", name="uq_order_item_product"),
    )
    op.create_index("ix_order_items_product_id", "order_items", ["product_id"])


def downgrade() -> None:
    op.drop_index("ix_order_items_product_id", table_name="order_items")
    op.drop_table("order_items")
    op.drop_index("ix_orders_branch_id", table_name="orders")
    op.drop_table("orders")
    op.drop_table("products")
    op.drop_table("branches")
