import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import APIRouter, FastAPI

from src.api.admin.router import router as admin_router
from src.api.auth.router import router as auth_router
from src.api.builds.router import router as builds_router
from src.api.cart.router import router as cart_router
from src.api.catalog.router import router as catalog_router
from src.api.configurator.router import router as configurator_router
from src.api.healthcheck.router import router as healthcheck_router
from src.api.orders.router import router as orders_router
from src.api.users.router import router as users_router
from src.config import Settings, get_settings
from src.core.database.connection import engine
from src.exceptions import register_exception_handlers
from src.middlewares import register_middlewares

# Все роутеры приложения. Новый модуль = новая строка здесь.
ROUTERS: tuple[APIRouter, ...] = (
    healthcheck_router,
    auth_router,
    users_router,
    catalog_router,
    builds_router,
    configurator_router,
    cart_router,
    orders_router,
    admin_router,
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    yield
    await engine.dispose()


def include_routers(app: FastAPI, prefix: str) -> None:
    for router in ROUTERS:
        app.include_router(router, prefix=prefix)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=logging.DEBUG if settings.DEBUG else logging.INFO)

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan,
    )
    register_middlewares(app, settings)
    register_exception_handlers(app)
    include_routers(app, settings.API_PREFIX)
    return app


app = create_app()


def run() -> None:
    settings = get_settings()
    uvicorn.run("src.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)


if __name__ == "__main__":
    run()
