from decimal import Decimal

from src.api.builds.mappers import to_build_short
from src.api.builds.pricing import ZERO
from src.api.builds.repository import AbstractBuildRepository
from src.api.cart.exceptions import CartItemNotFoundError, CartQuantityLimitError, ProductUnavailableError
from src.api.cart.lines import describe_cart_item
from src.api.cart.repository import AbstractCartRepository
from src.api.cart.schemas import MAX_ITEM_QUANTITY, CartItemCreate, CartItemRead, CartItemUpdate, CartRead
from src.api.catalog.repository import AbstractComponentRepository
from src.api.catalog.schemas import ComponentShort
from src.core.database.unit_of_work import AbstractUnitOfWork
from src.core.models import Cart, CartItem


class CartService:
    def __init__(
        self,
        carts: AbstractCartRepository,
        components: AbstractComponentRepository,
        builds: AbstractBuildRepository,
        uow: AbstractUnitOfWork,
        assembly_fee: Decimal,
    ) -> None:
        self._carts = carts
        self._components = components
        self._builds = builds
        self._uow = uow
        self._assembly_fee = assembly_fee

    async def get_cart(self, user_id: int) -> CartRead:
        cart = await self._carts.get_by_user(user_id)
        return self._to_read(cart)

    async def add_item(self, user_id: int, data: CartItemCreate) -> CartRead:
        await self._ensure_product_available(user_id, data)
        cart = await self._get_or_create_cart(user_id)

        existing = next(
            (
                item
                for item in cart.items
                if (data.component_id is not None and item.component_id == data.component_id)
                or (data.build_id is not None and item.build_id == data.build_id)
            ),
            None,
        )
        if existing is not None:
            new_quantity = existing.quantity + data.quantity
            if new_quantity > MAX_ITEM_QUANTITY:
                raise CartQuantityLimitError
            existing.quantity = new_quantity
        else:
            await self._carts.add_item(
                cart, CartItem(component_id=data.component_id, build_id=data.build_id, quantity=data.quantity)
            )

        await self._uow.commit()
        return await self.get_cart(user_id)

    async def update_item(self, user_id: int, item_id: int, data: CartItemUpdate) -> CartRead:
        cart, item = await self._get_item(user_id, item_id)
        item.quantity = data.quantity
        await self._uow.commit()
        return await self.get_cart(user_id)

    async def remove_item(self, user_id: int, item_id: int) -> CartRead:
        cart, item = await self._get_item(user_id, item_id)
        await self._carts.remove_item(cart, item)
        await self._uow.commit()
        return await self.get_cart(user_id)

    async def clear(self, user_id: int) -> None:
        cart = await self._carts.get_by_user(user_id)
        if cart is not None and cart.items:
            await self._carts.clear(cart)
            await self._uow.commit()

    async def _ensure_product_available(self, user_id: int, data: CartItemCreate) -> None:
        if data.component_id is not None:
            component = await self._components.get(data.component_id)
            if component is None or not component.is_active:
                raise ProductUnavailableError
            return

        assert data.build_id is not None
        build = await self._builds.get(data.build_id)
        is_public_preset = build is not None and build.is_preset and build.is_published
        is_own_configuration = build is not None and not build.is_preset and build.owner_id == user_id
        if not (is_public_preset or is_own_configuration):
            raise ProductUnavailableError

    async def _get_or_create_cart(self, user_id: int) -> Cart:
        cart = await self._carts.get_by_user(user_id)
        if cart is None:
            cart = Cart(user_id=user_id, items=[])
            await self._carts.add(cart)
        return cart

    async def _get_item(self, user_id: int, item_id: int) -> tuple[Cart, CartItem]:
        cart = await self._carts.get_by_user(user_id)
        item = next((i for i in cart.items if i.id == item_id), None) if cart else None
        if cart is None or item is None:
            raise CartItemNotFoundError
        return cart, item

    def _to_read(self, cart: Cart | None) -> CartRead:
        if cart is None:
            return CartRead(items=[], total_quantity=0, total_price=ZERO)

        items: list[CartItemRead] = []
        for item in cart.items:
            line = describe_cart_item(item, self._assembly_fee)
            items.append(
                CartItemRead(
                    id=item.id,
                    component=ComponentShort.model_validate(item.component) if item.component else None,
                    build=to_build_short(item.build, self._assembly_fee) if item.build else None,
                    quantity=item.quantity,
                    unit_price=line.unit_price,
                    line_total=line.line_total,
                    is_available=line.is_available,
                )
            )
        return CartRead(
            items=items,
            total_quantity=sum(i.quantity for i in items),
            total_price=sum((i.line_total for i in items), ZERO),
        )
