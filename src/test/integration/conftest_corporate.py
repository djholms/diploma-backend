"""
Conftest для корпоративних тестів (employees & corporate_orders).
Не змінює глобальний conftest, щоб уникнути конфліктів з POS тестами.
"""
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession

from src.data.database import get_async_session


def create_corporate_test_app() -> FastAPI:
    """Створює FastAPI застосунок з роутерами для корпоративних тестів"""
    from src.web.routers import auth, employees, corporate_orders, menu
    
    app = FastAPI(title="Corporate Test App")
    app.include_router(auth.router, prefix="/api")
    app.include_router(employees.router, prefix="/api")
    app.include_router(corporate_orders.router, prefix="/api")
    app.include_router(menu.router)  # Потрібен для корпоративних замовлень
    
    return app


@pytest_asyncio.fixture(scope="function")
async def corporate_client(test_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """HTTP клієнт для корпоративних тестів"""
    async def override_get_async_session():
        yield test_session
    
    app = create_corporate_test_app()
    app.dependency_overrides[get_async_session] = override_get_async_session
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()
