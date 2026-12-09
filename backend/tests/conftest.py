"""
Pytest configuration, fixtures and test database setup.
All tests run against an in-memory / test PostgreSQL database
so they never touch the production data.
"""
import asyncio
import pytest
import pytest_asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool

from app.main import app
from app.db.database import Base, get_db
from app.core.security import hash_password

# ── Test database (SQLite async for speed, or set TEST_DATABASE_URL env) ──────
import os
TEST_DB_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://bigdata:bigdata_secure_password@localhost:5432/ecommerce_bigdata_test"
)

test_engine = create_async_engine(TEST_DB_URL, poolclass=NullPool, echo=False)
TestSessionLocal = async_sessionmaker(
    bind=test_engine, class_=AsyncSession,
    expire_on_commit=False, autoflush=False, autocommit=False
)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_db():
    """Create all tables before tests, drop after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """FastAPI test client with dependency override for DB."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_token(client: AsyncClient) -> str:
    """Register and log in an admin user, return access token."""
    from app.models.models import User
    from app.db.database import get_db as real_get_db

    # Register
    resp = await client.post("/api/v1/auth/register", json={
        "username": "testadmin",
        "email":    "testadmin@test.local",
        "password": "TestAdmin@1234",
        "role":     "admin",
    })
    # Login
    resp = await client.post("/api/v1/auth/login", json={
        "email":    "testadmin@test.local",
        "password": "TestAdmin@1234",
    })
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest_asyncio.fixture
async def analyst_token(client: AsyncClient) -> str:
    resp = await client.post("/api/v1/auth/register", json={
        "username": "testanalyst",
        "email":    "analyst@test.local",
        "password": "TestAnalyst@1234",
        "role":     "analyst",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email":    "analyst@test.local",
        "password": "TestAnalyst@1234",
    })
    assert resp.status_code == 200
    return resp.json()["access_token"]
