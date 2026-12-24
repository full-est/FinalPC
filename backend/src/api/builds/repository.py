from abc import ABC, abstractmethod

from sqlalchemy import exists, func, select
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from src.api.catalog.repository import component_load_options
from src.core.models import Build, BuildComponent, Component
from src.repositories.abstract import AbstractRepository
from src.repositories.sqlalchemy_repository import SQLAlchemyRepository


def build_load_options() -> tuple[LoaderOption, ...]:
    """Сборка вместе с комплектующими — всё, что нужно для расчёта цены и наличия."""
    return (selectinload(Build.items).selectinload(BuildComponent.component).options(*component_load_options()),)


class AbstractBuildRepository(AbstractRepository[Build], ABC):
    @abstractmethod
    async def list_presets(
        self, limit: int, offset: int, *, is_published: bool | None = True, sort: str | None = None
    ) -> tuple[list[Build], int]:
        """Готовые сборки + общее количество. is_published=None — все (для админки)."""

    @abstractmethod
    async def list_by_owner(self, owner_id: int) -> list[Build]: ...

    @abstractmethod
    async def get_detailed(self, build_id: int) -> Build | None: ...

    @abstractmethod
    async def get_by_slug(self, slug: str) -> Build | None: ...

    @abstractmethod
    async def is_component_used(self, component_id: int) -> bool:
        """Входит ли комплектующая хотя бы в одну сборку (готовую или пользовательскую)."""

    @abstractmethod
    async def replace_items(self, build: Build, items: list[tuple[int, int]]) -> None:
        """Полностью заменить состав сборки. items — пары (component_id, quantity)."""


class BuildRepository(SQLAlchemyRepository[Build], AbstractBuildRepository):
    model = Build

    async def list_presets(
        self, limit: int, offset: int, *, is_published: bool | None = True, sort: str | None = None
    ) -> tuple[list[Build], int]:
        condition = Build.is_preset.is_(True)
        if is_published is not None:
            condition &= Build.is_published.is_(is_published)

        ordering = Build.created_at.desc()
        if sort:
            subtotal = (
                select(func.sum(Component.price * BuildComponent.quantity))
                .select_from(BuildComponent)
                .join(Component, Component.id == BuildComponent.component_id)
                .where(BuildComponent.build_id == Build.id)
                .scalar_subquery()
            )
            price = func.coalesce(Build.sale_price, subtotal, 0)
            ordering = price.desc() if sort == "price_desc" else price.asc()

        total = await self._session.scalar(select(func.count()).select_from(Build).where(condition))
        result = await self._session.scalars(
            select(Build)
            .where(condition)
            .options(*build_load_options())
            .order_by(ordering, Build.id)
            .limit(limit)
            .offset(offset)
        )
        return list(result), total or 0

    async def list_by_owner(self, owner_id: int) -> list[Build]:
        result = await self._session.scalars(
            select(Build)
            .where(Build.owner_id == owner_id, Build.is_preset.is_(False))
            .options(*build_load_options())
            .order_by(Build.updated_at.desc())
        )
        return list(result)

    async def get_detailed(self, build_id: int) -> Build | None:
        # populate_existing — чтобы после add/replace_items подтянуть свежие связи.
        return await self._session.scalar(
            select(Build)
            .where(Build.id == build_id)
            .options(*build_load_options())
            .execution_options(populate_existing=True)
        )

    async def get_by_slug(self, slug: str) -> Build | None:
        return await self._session.scalar(select(Build).where(Build.slug == slug))

    async def is_component_used(self, component_id: int) -> bool:
        return bool(
            await self._session.scalar(select(exists().where(BuildComponent.component_id == component_id)))
        )

    async def replace_items(self, build: Build, items: list[tuple[int, int]]) -> None:
        # Сначала удаляем старые строки отдельным flush: иначе вставка той же
        # комплектующей конфликтует по первичному ключу (build_id, component_id).
        build.items.clear()
        await self._session.flush()
        build.items.extend(BuildComponent(component_id=cid, quantity=qty) for cid, qty in items)
        await self._session.flush()
