from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.db import make_engine
from app.models import Branch, Product


def main() -> None:
    engine = make_engine()
    try:
        with Session(engine) as session, session.begin():
            session.execute(insert(Branch).values(name="Филиал «Пример»").on_conflict_do_nothing(index_elements=["name"]))
            session.execute(insert(Product).values([
                {"name": "Учебный ролл", "price_kopecks": 32_000},
                {"name": "Учебный удон", "price_kopecks": 45_000},
            ]).on_conflict_do_nothing(index_elements=["name"]))
        print("Учебные справочники готовы. Идентификаторы доступны через GET /branches и GET /products.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
