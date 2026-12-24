from fastapi import APIRouter, Response, status

from src.api.healthcheck.dependencies import HealthServiceDep
from src.api.healthcheck.schemas import HealthRead

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthRead)
async def healthcheck(response: Response, service: HealthServiceDep) -> HealthRead:
    result = await service.check()
    if result.status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
