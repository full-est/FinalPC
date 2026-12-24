from fastapi import APIRouter, Depends

from src.api.admin.builds.router import router as builds_router
from src.api.admin.catalog.router import router as catalog_router
from src.api.admin.orders.router import router as orders_router
from src.api.admin.users.router import router as users_router
from src.api.auth.dependencies import get_current_admin

# Проверка роли висит на всём роутере: ни один эндпоинт /admin/* не доступен без прав админа.
router = APIRouter(prefix="/admin", dependencies=[Depends(get_current_admin)])

for sub_router in (catalog_router, builds_router, orders_router, users_router):
    router.include_router(sub_router)
