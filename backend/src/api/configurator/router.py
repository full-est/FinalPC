from fastapi import APIRouter, status

from src.api.auth.dependencies import CurrentUser
from src.api.builds.schemas import BuildRead, BuildShort
from src.api.configurator.dependencies import ConfiguratorServiceDep
from src.api.configurator.schemas import ConfigurationCheckRequest, ConfigurationCheckResult, ConfigurationSave

router = APIRouter(prefix="/configurator", tags=["Configurator"])


@router.post("/check", response_model=ConfigurationCheckResult)
async def check_configuration(
    data: ConfigurationCheckRequest, service: ConfiguratorServiceDep
) -> ConfigurationCheckResult:
    """Проверка совместимости и расчёт цены. Доступна без авторизации."""
    return await service.check(data)


@router.get("/configurations", response_model=list[BuildShort])
async def list_configurations(user: CurrentUser, service: ConfiguratorServiceDep) -> list[BuildShort]:
    return await service.list_configurations(user.id)


@router.post("/configurations", response_model=BuildRead, status_code=status.HTTP_201_CREATED)
async def create_configuration(
    data: ConfigurationSave, user: CurrentUser, service: ConfiguratorServiceDep
) -> BuildRead:
    return await service.create_configuration(user.id, data)


@router.get("/configurations/{build_id}", response_model=BuildRead)
async def get_configuration(build_id: int, user: CurrentUser, service: ConfiguratorServiceDep) -> BuildRead:
    return await service.get_configuration(user.id, build_id)


@router.put("/configurations/{build_id}", response_model=BuildRead)
async def update_configuration(
    build_id: int, data: ConfigurationSave, user: CurrentUser, service: ConfiguratorServiceDep
) -> BuildRead:
    return await service.update_configuration(user.id, build_id, data)


@router.delete("/configurations/{build_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_configuration(build_id: int, user: CurrentUser, service: ConfiguratorServiceDep) -> None:
    await service.delete_configuration(user.id, build_id)
