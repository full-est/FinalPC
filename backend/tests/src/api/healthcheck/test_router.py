import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from src.api.healthcheck.dependencies import get_health_service
from src.api.healthcheck.repository import AbstractHealthRepository
from src.api.healthcheck.service import HealthService


class StubHealthRepository(AbstractHealthRepository):
    def __init__(self, alive: bool) -> None:
        self._alive = alive

    async def ping(self) -> bool:
        return self._alive


@pytest.mark.parametrize(("alive", "status_code", "database"), [(True, 200, "ok"), (False, 503, "unavailable")])
async def test_healthcheck(app: FastAPI, client: AsyncClient, alive: bool, status_code: int, database: str) -> None:
    app.dependency_overrides[get_health_service] = lambda: HealthService(StubHealthRepository(alive))

    response = await client.get("/health")

    assert response.status_code == status_code
    assert response.json()["database"] == database
    assert "X-Request-ID" in response.headers
