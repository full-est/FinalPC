from typing import Annotated

from fastapi import Depends

from src.api.builds.dependencies import AssemblyFeeDep, BuildRepositoryDep
from src.api.cart.repository import AbstractCartRepository, CartRepository
from src.api.cart.service import CartService
from src.api.catalog.dependencies import ComponentRepositoryDep
from src.core.database.connection import SessionDep
from src.core.database.unit_of_work import UnitOfWorkDep


def get_cart_repository(session: SessionDep) -> AbstractCartRepository:
    return CartRepository(session)


CartRepositoryDep = Annotated[AbstractCartRepository, Depends(get_cart_repository)]


def get_cart_service(
    carts: CartRepositoryDep,
    components: ComponentRepositoryDep,
    builds: BuildRepositoryDep,
    uow: UnitOfWorkDep,
    assembly_fee: AssemblyFeeDep,
) -> CartService:
    return CartService(carts, components, builds, uow, assembly_fee)


CartServiceDep = Annotated[CartService, Depends(get_cart_service)]
