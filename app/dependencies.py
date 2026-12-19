from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.services.orders import OrderService


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        yield session


def get_order_service(session: Annotated[Session, Depends(get_session)]) -> OrderService:
    return OrderService(session)
