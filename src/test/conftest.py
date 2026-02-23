"""Test configuration and fixtures"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import StaticPool
from httpx import AsyncClient, ASGITransport
from typing import AsyncGenerator
from fastapi import FastAPI

from src.data.database import Base, get_async_session
from src.data.models.user import User, Role
from src.data.models.menu import Category, MenuItem
from src.data.models.order import Order, OrderItem, Payment
from src.data.models.employee import Employee
from src.data.models.corporate_order import CorporateOrder, CorporateOrderItem, MealDistribution
from src.service.security import get_password_hash
from src.config import settings


# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Protected admin credentials from .env
# Bcrypt has a 72 byte limit, so truncate password if needed
PROTECTED_ADMIN_USERNAME = settings.admin_username
PROTECTED_ADMIN_PASSWORD = settings.admin_password[:72] if len(settings.admin_password) > 72 else settings.admin_password


# Create test app without lifespan to avoid database initialization issues
def create_test_app() -> FastAPI:
    """Create FastAPI app for testing without lifespan events"""
    from src.web.routers import auth
    from src.web.routers import users
    from src.web.routers import roles
    from src.web.routers import menu
    from src.web.routers import orders
    from src.web.routers import employees
    from src.web.routers import corporate_orders
    
    test_app = FastAPI(title="Test App")
    test_app.include_router(auth.router, prefix="/api")
    test_app.include_router(users.router, prefix="/api")
    test_app.include_router(roles.router, prefix="/api")
    test_app.include_router(menu.router)
    test_app.include_router(orders.router)
    test_app.include_router(employees.router, prefix="/api")
    test_app.include_router(corporate_orders.router, prefix="/api")
    
    return test_app


# Lazy initialization - only create app when needed
_app = None

def get_test_app() -> FastAPI:
    """Get or create test app instance"""
    global _app
    if _app is None:
        _app = create_test_app()
    return _app


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    """Create test database engine"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        poolclass=StaticPool,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def test_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session"""
    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def client(test_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test HTTP client"""
    async def override_get_async_session():
        yield test_session
    
    app = get_test_app()
    app.dependency_overrides[get_async_session] = override_get_async_session
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_role(test_session: AsyncSession) -> Role:
    """Create test role"""
    role = Role(
        name="test_role",
        description="Test Role",
        is_active=True
    )
    test_session.add(role)
    await test_session.commit()
    await test_session.refresh(role)
    return role


@pytest_asyncio.fixture
async def admin_role(test_session: AsyncSession) -> Role:
    """Create admin role"""
    role = Role(
        name="admin",
        description="Administrator",
        is_active=True
    )
    test_session.add(role)
    await test_session.commit()
    await test_session.refresh(role)
    return role


@pytest_asyncio.fixture
async def cashier_role(test_session: AsyncSession) -> Role:
    """Create cashier role"""
    role = Role(
        name="cashier",
        description="Cashier",
        is_active=True
    )
    test_session.add(role)
    await test_session.commit()
    await test_session.refresh(role)
    return role


@pytest_asyncio.fixture
async def test_user(test_session: AsyncSession, test_role: Role) -> User:
    """Create test user"""
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("testpass123"),
        full_name="Test User",
        is_active=True,
        is_superuser=False,
        roles=[test_role]
    )
    test_session.add(user)
    await test_session.commit()
    await test_session.refresh(user, ['roles'])
    return user


@pytest_asyncio.fixture
async def admin_user(test_session: AsyncSession, admin_role: Role) -> User:
    """Create admin user using protected credentials from .env"""
    user = User(
        username=PROTECTED_ADMIN_USERNAME,
        email=f"{PROTECTED_ADMIN_USERNAME}@example.com",
        hashed_password=get_password_hash(PROTECTED_ADMIN_PASSWORD),
        full_name="Admin User",
        is_active=True,
        is_superuser=True,
        roles=[admin_role]
    )
    test_session.add(user)
    await test_session.commit()
    await test_session.refresh(user, ['roles'])
    return user


@pytest_asyncio.fixture
async def cashier_user(test_session: AsyncSession, cashier_role: Role) -> User:
    """Create cashier user"""
    user = User(
        username="cashier",
        email="cashier@example.com",
        hashed_password=get_password_hash("cashier123"),
        full_name="Cashier User",
        is_active=True,
        is_superuser=False,
        roles=[cashier_role]
    )
    test_session.add(user)
    await test_session.commit()
    await test_session.refresh(user, ['roles'])
    return user


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, test_user: User) -> dict:
    """Get authentication headers for test user"""
    response = await client.post(
        "/api/auth/login",
        data={"username": "testuser", "password": "testpass123"}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin_headers(client: AsyncClient, admin_user: User) -> dict:
    """Get authentication headers for admin user using protected credentials"""
    response = await client.post(
        "/api/auth/login",
        data={"username": PROTECTED_ADMIN_USERNAME, "password": PROTECTED_ADMIN_PASSWORD}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def cashier_headers(client: AsyncClient, cashier_user: User) -> dict:
    """Get authentication headers for cashier user"""
    response = await client.post(
        "/api/auth/login",
        data={"username": "cashier", "password": "cashier123"}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin_token(client: AsyncClient, admin_user: User) -> str:
    """Get authentication token for admin user"""
    response = await client.post(
        "/api/auth/login",
        data={"username": PROTECTED_ADMIN_USERNAME, "password": PROTECTED_ADMIN_PASSWORD}
    )
    return response.json()["access_token"]


@pytest_asyncio.fixture
async def cashier_token(client: AsyncClient, cashier_user: User) -> str:
    """Get authentication token for cashier user"""
    response = await client.post(
        "/api/auth/login",
        data={"username": "cashier", "password": "cashier123"}
    )
    return response.json()["access_token"]


def is_protected_admin(username: str) -> bool:
    """Check if username belongs to protected admin from .env"""
    return username == PROTECTED_ADMIN_USERNAME


def get_protected_admin_id(user: User) -> int | None:
    """Get protected admin ID if it's the admin from .env"""
    if user.username == PROTECTED_ADMIN_USERNAME:
        return user.id
    return None


