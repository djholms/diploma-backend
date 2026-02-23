"""Quick script to create admin user from .env configuration

DEPRECATED: Use init_system.py instead for full system initialization.
This script is kept for backward compatibility.
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data.database import async_session_maker
from src.data.models.user import User, Role
from src.service.security import get_password_hash
from src.config import settings
from sqlalchemy import select


async def create_default_data():
    """Create default roles and admin user from .env configuration"""
    print("\nWARNING: This script is deprecated.")
    print("Please use 'python init_system.py' for full system initialization.\n")
    
    async with async_session_maker() as session:
        # Check if roles exist
        result = await session.execute(select(Role))
        existing_roles = result.scalars().all()
        
        if not existing_roles:
            print("Creating default roles...")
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
            print("✓ Default roles created")
        
        # Get admin role
        result = await session.execute(select(Role).where(Role.name == "admin"))
        admin_role = result.scalar_one_or_none()
        
        if not admin_role:
            print("✗ Admin role not found")
            return
        
        # Check if admin exists
        result = await session.execute(
            select(User).where(User.username == settings.admin_username)
        )
        existing_admin = result.scalar_one_or_none()
        
        if existing_admin:
            print(f"✓ Admin user '{settings.admin_username}' already exists")
            return
        
        # Create admin user from .env
        print(f"Creating admin user '{settings.admin_username}' from .env...")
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
        print("\nCredentials from .env:")
        print(f"  Username: {settings.admin_username}")
        print(f"  Password: {settings.admin_password}")



if __name__ == "__main__":
    asyncio.run(create_default_data())
