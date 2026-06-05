import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.main import app
from app.db.database import Base, get_db
from app.config import settings

# Override API key for tests
settings.API_KEY = "test-key"

_TEST_DB_URL = "sqlite+aiosqlite:///:memory:"
_test_engine = create_async_engine(_TEST_DB_URL)
_TestSession = async_sessionmaker(_test_engine, expire_on_commit=False)


async def _override_db() -> AsyncSession:  # type: ignore[return]
    async with _TestSession() as session:
        yield session


app.dependency_overrides[get_db] = _override_db


@pytest_asyncio.fixture(autouse=True, scope="session")
async def create_test_tables():
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client() -> AsyncClient:  # type: ignore[return]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


AUTH = {"Authorization": "Bearer test-key"}
