from fastapi import APIRouter, status

from src.api.auth.dependencies import CurrentUser
from src.api.cart.dependencies import CartServiceDep
from src.api.cart.schemas import CartItemCreate, CartItemUpdate, CartRead

router = APIRouter(prefix="/cart", tags=["Cart"])


@router.get("", response_model=CartRead)
async def get_cart(user: CurrentUser, service: CartServiceDep) -> CartRead:
    return await service.get_cart(user.id)


@router.post("/items", response_model=CartRead, status_code=status.HTTP_201_CREATED)
async def add_item(data: CartItemCreate, user: CurrentUser, service: CartServiceDep) -> CartRead:
    return await service.add_item(user.id, data)


@router.patch("/items/{item_id}", response_model=CartRead)
async def update_item(item_id: int, data: CartItemUpdate, user: CurrentUser, service: CartServiceDep) -> CartRead:
    return await service.update_item(user.id, item_id, data)


@router.delete("/items/{item_id}", response_model=CartRead)
async def remove_item(item_id: int, user: CurrentUser, service: CartServiceDep) -> CartRead:
    return await service.remove_item(user.id, item_id)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_cart(user: CurrentUser, service: CartServiceDep) -> None:
    await service.clear(user.id)
