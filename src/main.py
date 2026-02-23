"""Spasinnya Food System API - Main application entry point"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from src.config import settings
from src.data.database import init_db, async_session_maker
from src.web.routers import auth
from src.web.routers import users
from src.web.routers import roles
from src.web.routers import menu
from src.web.routers import orders
from src.web.routers import employees
from src.web.routers import corporate_orders
from src.utils.logger import app_logger, logger
import time


async def initialize_system():
    """Initialize system: database, roles, and admin user"""
    from sqlalchemy import select
    from src.data.models.user import User, Role
    from src.data.models.menu import Category, MenuItem
    from src.data.models.order import Order, OrderItem, Payment
    from src.data.models.employee import Employee
    from src.data.models.corporate_order import CorporateOrder, CorporateOrderItem, MealDistribution
    from src.service.security import get_password_hash
    
    # Initialize database tables
    await init_db()
    logger.success("✅ Database tables created")
    
    # Create default roles and admin user
    async with async_session_maker() as session:
        # Create default roles if they don't exist
        result = await session.execute(select(Role))
        existing_roles = result.scalars().all()
        
        if not existing_roles:
            logger.info("📝 Creating default roles...")
            roles_data = [
                {"name": "admin", "description": "Адміністратор системи", "is_active": True},
                {"name": "manager", "description": "Менеджер закладу", "is_active": True},
                {"name": "cashier", "description": "Касир", "is_active": True},
                {"name": "cook", "description": "Кухар", "is_active": True},
                {"name": "waiter", "description": "Офіціант", "is_active": True},
            ]
            
            for role_data in roles_data:
                role = Role(**role_data)
                session.add(role)
            
            await session.commit()
            logger.success("✅ Default roles created")
        else:
            logger.info("✓ Roles already exist")
        
        # Create admin user if it doesn't exist
        result = await session.execute(select(Role).where(Role.name == "admin"))
        admin_role = result.scalar_one_or_none()
        
        if admin_role:
            result = await session.execute(
                select(User).where(User.username == settings.admin_username)
            )
            existing_admin = result.scalar_one_or_none()
            
            if not existing_admin:
                logger.info(f"👤 Creating admin user '{settings.admin_username}'...")
                admin_user = User(
                    username=settings.admin_username,
                    email=f"{settings.admin_username}@spasinnya.local",
                    hashed_password=get_password_hash(settings.admin_password),
                    full_name="System Administrator",
                    is_active=True,
                    is_superuser=True,
                    roles=[admin_role]
                )
                
                session.add(admin_user)
                await session.commit()
                logger.success(f"✅ Admin user created - Username: {settings.admin_username}")
            else:
                logger.info(f"✓ Admin user '{settings.admin_username}' already exists")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup: Initialize database
    logger.info("🚀 Starting Spasinnya Food System API")
    logger.info(f"📦 Version: {settings.app_version}")
    logger.info(f"🔧 Debug mode: {settings.debug}")
    
    await initialize_system()
    logger.success("✅ System initialized successfully")
    
    yield
    
    # Shutdown: cleanup if needed
    logger.info("🛑 Shutting down application")
    logger.success("👋 Application shutdown completed")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API for Spasinnya Food System",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(roles.router, prefix="/api")
app.include_router(menu.router, prefix="/api")
app.include_router(orders.router, prefix="/api")
app.include_router(employees.router, prefix="/api")
app.include_router(corporate_orders.router, prefix="/api")


# Logging middleware for HTTP requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests with response time"""
    start_time = time.time()
    
    # Log request
    logger.bind(access=True).info(
        f"➡️  {request.method} {request.url.path} - Client: {request.client.host if request.client else 'unknown'}"
    )
    
    # Process request
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        
        # Log response
        status_emoji = "✅" if response.status_code < 400 else "❌"
        logger.bind(access=True).info(
            f"{status_emoji} {request.method} {request.url.path} - Status: {response.status_code} - Time: {process_time:.3f}s"
        )
        
        # Add custom header with process time
        response.headers["X-Process-Time"] = str(process_time)
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        # Log error message for access log
        logger.error(
            f"❌ {request.method} {request.url.path} - Error: {str(e)} - Time: {process_time:.3f}s"
        )
        # Log full exception with traceback
        logger.exception(
            f"Exception during request processing: {request.method} {request.url.path}"
        )
        raise


@app.get("/")
async def root():
    """Root endpoint"""
    logger.debug("Root endpoint accessed")
    return {
        "message": "Spasinnya Food System API",
        "version": settings.app_version,
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )