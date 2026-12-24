from typing import Annotated

from fastapi import Depends

from src.api.healthcheck.repository import HealthRepository
from src.api.healthcheck.service import HealthService
from src.core.database.connection import SessionDep


def get_health_service(session: SessionDep) -> HealthService:
    return HealthService(HealthRepository(session))


HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]
