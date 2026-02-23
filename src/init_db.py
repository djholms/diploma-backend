"""Script to initialize database with default data"""
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from src.data.database import init_db, async_session_maker
from src.data.models.user import User, Role
from src.service.security import get_password_hash


async def create_default_roles():
    """Create default roles"""
    async with async_session_maker() as session:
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


async def create_admin_user():
    """Create default admin user"""
    async with async_session_maker() as session:
        # Get admin role
        from sqlalchemy import select
        result = await session.execute(select(Role).where(Role.name == "admin"))
        admin_role = result.scalar_one_or_none()
        
        if not admin_role:
            print("✗ Admin role not found")
            return
        
        # Create admin user
        admin_user = User(
            username="admin",
            email="admin@mdc.local",
            hashed_password=get_password_hash("admin123"),
            full_name="System Administrator",
            is_active=True,
            is_superuser=True,
            roles=[admin_role]
        )
        
        session.add(admin_user)
        await session.commit()
        print("✓ Admin user created (username: admin, password: admin123)")


async def main():
    """Main initialization function"""
    print("Starting database initialization...")
    
    # Initialize database tables
    await init_db()
    print("✓ Database tables created")
    
    # Create default roles
    await create_default_roles()
    
    # Create admin user
    await create_admin_user()
    
    print("\n" + "="*50)
    print("Database initialization completed!")
    print("="*50)
    print("\nDefault credentials:")
    print("  Username: admin")
    print("  Password: admin123")
    print("\nAPI Documentation: http://localhost:8000/docs")
    print("="*50)


if __name__ == "__main__":
    asyncio.run(main())
