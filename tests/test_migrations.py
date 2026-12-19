from alembic import command
from sqlalchemy import inspect, text

from app.db import make_engine


def test_upgrade_downgrade_and_model_sync(migration_config):
    engine = make_engine(migration_config.attributes["database_url"])
    business_tables = {"branches", "products", "orders", "order_items"}
    try:
        assert inspect(engine).get_table_names() == []

        command.upgrade(migration_config, "head")
        assert set(inspect(engine).get_table_names()) == business_tables | {"alembic_version"}
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT version_num FROM alembic_version")) == "0001_restaurant"
        command.check(migration_config)

        command.downgrade(migration_config, "base")
        assert not business_tables.intersection(inspect(engine).get_table_names())
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT version_num FROM alembic_version")) is None

        command.upgrade(migration_config, "head")
        assert business_tables.issubset(inspect(engine).get_table_names())
    finally:
        engine.dispose()
