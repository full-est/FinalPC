from typing import Literal

from src.schemas.base import BaseSchema


class HealthRead(BaseSchema):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "unavailable"]
