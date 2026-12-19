from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.controllers.orders import router
from app.db import make_engine
from app.services.errors import DomainError, InvalidOrder, NotFound, OrderConflict

STATUS_BY_ERROR = {NotFound: 404, InvalidOrder: 422, OrderConflict: 409}


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.engine = make_engine()
        try:
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(title="Учебный API заказов ресторана", version="1.0.0", lifespan=lifespan)

    @app.exception_handler(DomainError)
    async def handle_domain_error(_request: Request, error: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=STATUS_BY_ERROR[type(error)],
            content={"detail": {"code": error.code, "message": str(error)}},
        )

    app.include_router(router)
    return app


app = create_app()
