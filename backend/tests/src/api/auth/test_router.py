from httpx import AsyncClient


async def test_register_login_and_get_profile(client: AsyncClient) -> None:
    response = await client.post("/auth/register", json={"email": "user@example.com", "password": "password123"})
    assert response.status_code == 201, response.text

    response = await client.post("/auth/login", json={"email": "user@example.com", "password": "password123"})
    assert response.status_code == 200, response.text
    access_token = response.json()["access_token"]

    response = await client.get("/users/me", headers={"Authorization": f"Bearer {access_token}"})
    assert response.status_code == 200, response.text
    assert response.json()["email"] == "user@example.com"


async def test_duplicate_registration_returns_409(client: AsyncClient) -> None:
    payload = {"email": "user@example.com", "password": "password123"}
    await client.post("/auth/register", json=payload)
    response = await client.post("/auth/register", json=payload)
    assert response.status_code == 409
    assert response.json()["code"] == "user_already_exists"


async def test_short_password_is_rejected(client: AsyncClient) -> None:
    response = await client.post("/auth/register", json={"email": "user@example.com", "password": "short"})
    assert response.status_code == 422


async def test_protected_endpoint_without_token(client: AsyncClient) -> None:
    response = await client.get("/users/me")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_protected_endpoint_with_invalid_token(client: AsyncClient) -> None:
    response = await client.get("/users/me", headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"
