from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy.orm import Session

from app.db import database_url, make_engine

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def migration_config(tmp_path):
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["database_url"] = database_url(tmp_path / "test.sqlite3")
    return config


@pytest.fixture
def engine(migration_config):
    command.upgrade(migration_config, "head")
    engine = make_engine(migration_config.attributes["database_url"])
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as session:
        yield session
