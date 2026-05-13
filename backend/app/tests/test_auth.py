import pytest


@pytest.mark.asyncio
async def test_register_and_login(client):
    register = await client.post("/api/auth/register", json={"email": "hello@example.com", "password": "secret123"})
    assert register.status_code == 200
    assert register.json()["user"]["email"] == "hello@example.com"

    login = await client.post("/api/auth/login", json={"email": "hello@example.com", "password": "secret123"})
    assert login.status_code == 200
    assert login.json()["access_token"]


@pytest.mark.asyncio
async def test_login_rejects_invalid_password(client):
    await client.post("/api/auth/register", json={"email": "wrong@example.com", "password": "secret123"})
    response = await client.post("/api/auth/login", json={"email": "wrong@example.com", "password": "bad-pass"})
    assert response.status_code == 401
