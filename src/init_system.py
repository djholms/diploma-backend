"""System initialization script - creates database tables and admin user from .env"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from src.data.database import init_db, async_session_maker
from src.data.models.user import User, Role
# Import POS models to register them with SQLAlchemy
from src.data.models.menu import Category, MenuItem
from src.data.models.order import Order, OrderItem, Payment
# Import Corporate Meal models to register them with SQLAlchemy
from src.data.models.employee import Employee
from src.data.models.corporate_order import CorporateOrder, CorporateOrderItem, MealDistribution
from src.service.security import get_password_hash
from src.config import settings


async def create_default_roles(session):
    """Create default roles if they don't exist"""
    result = await session.execute(select(Role))
    existing_roles = result.scalars().all()
    
    if existing_roles:
        print("✓ Roles already exist")
        return existing_roles
    
    print("Creating default roles...")
    roles_data = [
        {"name": "admin", "description": "Адміністратор системи", "is_active": True},
        {"name": "manager", "description": "Менеджер закладу", "is_active": True},
        {"name": "cashier", "description": "Касир", "is_active": True},
        {"name": "cook", "description": "Кухар", "is_active": True},
        {"name": "waiter", "description": "Офіціант", "is_active": True},
    ]
    
    created_roles = []
    for role_data in roles_data:
        role = Role(**role_data)
        session.add(role)
        created_roles.append(role)
    
    await session.commit()
    print("✓ Default roles created")
    return created_roles


async def create_admin_user(session):
    """Create admin user from .env configuration"""
    # Get admin role
    result = await session.execute(select(Role).where(Role.name == "admin"))
    admin_role = result.scalar_one_or_none()
    
    if not admin_role:
        print("✗ Admin role not found")
        return None
    
    # Check if admin exists
    result = await session.execute(
        select(User).where(User.username == settings.admin_username)
    )
    existing_admin = result.scalar_one_or_none()
    
    if existing_admin:
        print(f"✓ Admin user '{settings.admin_username}' already exists")
        return existing_admin
    
    # Create admin user
    print(f"Creating admin user '{settings.admin_username}'...")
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
    print("✓ Admin user created")
    print("\n" + "="*60)
    print("Administrator credentials:")
    print(f"  Username: {settings.admin_username}")
    print(f"  Password: {settings.admin_password}")
    print("="*60 + "\n")
    
    return admin_user


async def init_system():
    """Initialize the entire system: database, roles, and admin user"""
    print("\n" + "="*60)
    print("INITIALIZING SPASINNYA FOOD SYSTEM")
    print("="*60 + "\n")
    
    # Step 1: Create database tables
    print("Step 1: Creating database tables...")
    try:
        await init_db()
        print("✓ Database tables created")
    except Exception as e:
        print(f"✗ Failed to create database tables: {e}")
        return False
    
    # Step 2: Create default roles and admin user
    async with async_session_maker() as session:
        try:
            await create_default_roles(session)
            await create_admin_user(session)
        except Exception as e:
            print(f"✗ Failed to create default data: {e}")
            return False
    
    print("\n" + "="*60)
    print("✓ SYSTEM INITIALIZATION COMPLETE")
    print("="*60 + "\n")
    print("Configuration source: .env file")
    print(f"App Name: {settings.app_name}")
    print(f"Version: {settings.app_version}")
    print(f"Database: {settings.database_url}")
    print(f"Debug Mode: {settings.debug}")
    print("\n" + "="*60 + "\n")
    
    return True


if __name__ == "__main__":
    success = asyncio.run(init_system())
    sys.exit(0 if success else 1)
