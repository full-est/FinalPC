import pytest
from httpx import AsyncClient

from src.core.models import UserRole
from tests.fakes import InMemoryUserRepository

PASSWORD = "password123"


async def login(client: AsyncClient, email: str) -> dict[str, str]:
    response = await client.post("/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
async def admin_headers(client: AsyncClient, user_repository: InMemoryUserRepository) -> dict[str, str]:
    response = await client.post("/auth/register", json={"email": "admin@example.com", "password": PASSWORD})
    user_repository.users[response.json()["id"]].role = UserRole.ADMIN
    return await login(client, "admin@example.com")


@pytest.fixture
async def user_id(client: AsyncClient) -> int:
    response = await client.post("/auth/register", json={"email": "user@example.com", "password": PASSWORD})
    return response.json()["id"]


async def test_admin_endpoints_require_auth(client: AsyncClient) -> None:
    assert (await client.get("/admin/users")).status_code == 401


async def test_regular_user_gets_403(client: AsyncClient, user_id: int) -> None:
    headers = await login(client, "user@example.com")
    response = await client.get("/admin/users", headers=headers)
    assert response.status_code == 403
    assert response.json()["code"] == "admin_required"


async def test_admin_lists_and_filters_users(client: AsyncClient, admin_headers: dict[str, str], user_id: int) -> None:
    page = (await client.get("/admin/users", headers=admin_headers)).json()
    assert page["total"] == 2

    page = (await client.get("/admin/users", params={"role": "admin"}, headers=admin_headers)).json()
    assert [u["email"] for u in page["items"]] == ["admin@example.com"]


async def test_blocked_user_cannot_log_in(client: AsyncClient, admin_headers: dict[str, str], user_id: int) -> None:
    response = await client.patch(f"/admin/users/{user_id}", json={"is_active": False}, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["is_active"] is False

    response = await client.post("/auth/login", json={"email": "user@example.com", "password": PASSWORD})
    assert response.status_code == 403
    assert response.json()["code"] == "inactive_user"


async def test_admin_cannot_demote_self(
    client: AsyncClient, admin_headers: dict[str, str], user_repository: InMemoryUserRepository
) -> None:
    admin = await user_repository.get_by_email("admin@example.com")
    assert admin is not None
    response = await client.patch(f"/admin/users/{admin.id}", json={"role": "user"}, headers=admin_headers)
    assert response.status_code == 400
    assert response.json()["code"] == "cannot_modify_self"


async def test_explicit_null_is_rejected(client: AsyncClient, admin_headers: dict[str, str], user_id: int) -> None:
    response = await client.patch(f"/admin/users/{user_id}", json={"role": None}, headers=admin_headers)
    assert response.status_code == 422
