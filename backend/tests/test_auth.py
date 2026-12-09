"""Unit and integration tests for authentication endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestAuthRegister:
    async def test_register_success(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "username": "newuser",
            "email":    "newuser@test.local",
            "password": "NewUser@1234",
            "role":     "user",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert "access_token"  in data
        assert "refresh_token" in data
        assert data["role"] == "user"

    async def test_register_duplicate_email(self, client: AsyncClient):
        payload = {"username": "dup", "email": "dup@test.local", "password": "Dup@12345", "role": "user"}
        await client.post("/api/v1/auth/register", json=payload)
        resp = await client.post("/api/v1/auth/register", json=payload)
        assert resp.status_code == 409

    async def test_register_weak_password(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "username": "weakpass",
            "email":    "weak@test.local",
            "password": "123",          # too short
            "role":     "user",
        })
        assert resp.status_code == 422

    async def test_register_invalid_role(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "username": "badrole",
            "email":    "badrole@test.local",
            "password": "BadRole@1234",
            "role":     "superuser",    # invalid
        })
        assert resp.status_code == 422


@pytest.mark.asyncio
class TestAuthLogin:
    async def test_login_success(self, client: AsyncClient):
        await client.post("/api/v1/auth/register", json={
            "username": "loginuser",
            "email":    "login@test.local",
            "password": "Login@1234",
            "role":     "user",
        })
        resp = await client.post("/api/v1/auth/login", json={
            "email":    "login@test.local",
            "password": "Login@1234",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0
        assert data["user_id"]
        assert data["role"] == "user"

    async def test_login_wrong_password(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/login", json={
            "email":    "login@test.local",
            "password": "WrongPassword@1",
        })
        assert resp.status_code == 401

    async def test_login_unknown_email(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/login", json={
            "email":    "nobody@nowhere.com",
            "password": "SomePassword@1",
        })
        assert resp.status_code == 401

    async def test_protected_route_without_token(self, client: AsyncClient):
        resp = await client.get("/api/v1/users/me")
        assert resp.status_code == 401

    async def test_protected_route_with_token(self, client: AsyncClient):
        await client.post("/api/v1/auth/register", json={
            "username": "meuser",
            "email":    "me@test.local",
            "password": "MeUser@1234",
            "role":     "user",
        })
        login_resp = await client.post("/api/v1/auth/login", json={
            "email": "me@test.local", "password": "MeUser@1234"
        })
        token = login_resp.json()["access_token"]
        resp = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200

    async def test_invalid_bearer_token(self, client: AsyncClient):
        resp = await client.get("/api/v1/users/me", headers={"Authorization": "Bearer invalid.token.here"})
        assert resp.status_code == 401


@pytest.mark.asyncio
class TestTokenRefresh:
    async def test_refresh_success(self, client: AsyncClient):
        await client.post("/api/v1/auth/register", json={
            "username": "refreshuser",
            "email":    "refresh@test.local",
            "password": "Refresh@1234",
            "role":     "user",
        })
        login = await client.post("/api/v1/auth/login", json={
            "email": "refresh@test.local", "password": "Refresh@1234"
        })
        refresh_token = login.json()["refresh_token"]
        resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_refresh_invalid_token(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": "not.a.valid.token"})
        assert resp.status_code == 401
