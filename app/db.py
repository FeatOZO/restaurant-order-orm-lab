from os import getenv
from pathlib import Path

from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase

DATABASE_PATH = Path(__file__).resolve().parents[1] / "restaurant.sqlite3"


class Base(DeclarativeBase):
    pass


def database_url(path: Path | None = None) -> URL:
    path = path if path is not None else Path(getenv('KPIR_SQLITE_FILE', str(DATABASE_PATH)))
    return URL.create("sqlite+pysqlite", database=str(path.resolve()))


def make_engine(url: URL | None = None) -> Engine:
    """Создать подключение к SQLite с включённым контролем внешних ключей."""
    engine = create_engine(url if url is not None else database_url())

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    return engine
