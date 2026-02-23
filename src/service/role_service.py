"""Role service - business logic for role management"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.data.models.user import Role
from src.model.user import RoleCreate, RoleUpdate


class RoleService:
    """Service for managing roles"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_role_by_id(self, role_id: int) -> Optional[Role]:
        """Get role by ID"""
        result = await self.db.execute(
            select(Role).where(Role.id == role_id)
        )
        return result.scalar_one_or_none()
    
    async def get_role_by_name(self, name: str) -> Optional[Role]:
        """Get role by name"""
        result = await self.db.execute(
            select(Role).where(Role.name == name)
        )
        return result.scalar_one_or_none()
    
    async def get_all_roles(
        self, 
        skip: int = 0, 
        limit: int = 100,
        active_only: bool = False
    ) -> List[Role]:
        """Get all roles with pagination"""
        query = select(Role)
        
        if active_only:
            query = query.where(Role.is_active == True)
        
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def create_role(self, role_data: RoleCreate) -> Role:
        """Create a new role"""
        role = Role(**role_data.model_dump())
        self.db.add(role)
        await self.db.commit()
        await self.db.refresh(role)
        return role
    
    async def update_role(self, role_id: int, role_data: RoleUpdate) -> Optional[Role]:
        """Update an existing role"""
        role = await self.get_role_by_id(role_id)
        
        if not role:
            return None
        
        update_data = role_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(role, field, value)
        
        await self.db.commit()
        await self.db.refresh(role)
        return role
    
    async def delete_role(self, role_id: int) -> bool:
        """Delete a role"""
        role = await self.get_role_by_id(role_id)
        
        if not role:
            return False
        
        await self.db.delete(role)
        await self.db.commit()
        return True
    
    async def count_roles(self) -> int:
        """Count total number of roles"""
        result = await self.db.execute(select(Role))
        return len(list(result.scalars().all()))
