from src.api.healthcheck.repository import AbstractHealthRepository
from src.api.healthcheck.schemas import HealthRead


class HealthService:
    def __init__(self, repository: AbstractHealthRepository) -> None:
        self._repository = repository

    async def check(self) -> HealthRead:
        database_ok = await self._repository.ping()
        return HealthRead(
            status="ok" if database_ok else "degraded",
            database="ok" if database_ok else "unavailable",
        )
