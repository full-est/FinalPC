from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.api.builds.repository import build_load_options
from src.api.catalog.repository import component_load_options
from src.core.models import Cart, CartItem
from src.repositories.abstract import AbstractRepository
from src.repositories.sqlalchemy_repository import SQLAlchemyRepository


class AbstractCartRepository(AbstractRepository[Cart], ABC):
    @abstractmethod
    async def get_by_user(self, user_id: int) -> Cart | None:
        """Корзина со всеми позициями, товарами, сборками и остатками."""

    @abstractmethod
    async def add_item(self, cart: Cart, item: CartItem) -> None: ...

    @abstractmethod
    async def remove_item(self, cart: Cart, item: CartItem) -> None: ...

    @abstractmethod
    async def clear(self, cart: Cart) -> None: ...


class CartRepository(SQLAlchemyRepository[Cart], AbstractCartRepository):
    model = Cart

    async def get_by_user(self, user_id: int) -> Cart | None:
        return await self._session.scalar(
            select(Cart)
            .where(Cart.user_id == user_id)
            .options(
                selectinload(Cart.items).options(
                    selectinload(CartItem.component).options(*component_load_options()),
                    selectinload(CartItem.build).options(*build_load_options()),
                )
            )
            .execution_options(populate_existing=True)
        )

    async def add_item(self, cart: Cart, item: CartItem) -> None:
        cart.items.append(item)
        await self._session.flush()

    async def remove_item(self, cart: Cart, item: CartItem) -> None:
        cart.items.remove(item)
        await self._session.flush()

    async def clear(self, cart: Cart) -> None:
        cart.items.clear()
        await self._session.flush()
