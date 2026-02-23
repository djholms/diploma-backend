"""User service - business logic for user management"""
from typing import List, Optional
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from src.data.models.user import User, Role
from src.model.user import UserCreate, UserUpdate
from src.service.security import get_password_hash, verify_password


class UserService:
    """Service for managing users"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID with roles"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.roles))
            .where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username with roles"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.roles))
            .where(User.username == username)
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()
    
    async def get_all_users(
        self,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = False
    ) -> List[User]:
        """Get all users with pagination"""
        query = select(User).options(selectinload(User.roles))
        
        if active_only:
            query = query.where(User.is_active == True)
        
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def create_user(self, user_data: UserCreate) -> User:
        """Create a new user"""
        # Hash password
        hashed_password = get_password_hash(user_data.password)
        
        # Create user without roles first
        user_dict = user_data.model_dump(exclude={'password', 'role_ids'})
        user = User(**user_dict, hashed_password=hashed_password)
        
        # Add roles if provided
        if user_data.role_ids:
            roles = await self.db.execute(
                select(Role).where(Role.id.in_(user_data.role_ids))
            )
            user.roles = list(roles.scalars().all())
        
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user, ['roles'])
        return user
    
    async def update_user(self, user_id: int, user_data: UserUpdate) -> Optional[User]:
        """Update an existing user"""
        user = await self.get_user_by_id(user_id)
        
        if not user:
            return None
        
        update_data = user_data.model_dump(exclude_unset=True, exclude={'password', 'role_ids'})
        
        # Update password if provided
        if user_data.password:
            user.hashed_password = get_password_hash(user_data.password)
        
        # Update roles if provided
        if user_data.role_ids is not None:
            roles = await self.db.execute(
                select(Role).where(Role.id.in_(user_data.role_ids))
            )
            user.roles = list(roles.scalars().all())
        
        # Update other fields
        for field, value in update_data.items():
            setattr(user, field, value)
        
        await self.db.commit()
        await self.db.refresh(user, ['roles'])
        return user
    
    async def delete_user(self, user_id: int) -> bool:
        """Delete a user"""
        user = await self.get_user_by_id(user_id)
        
        if not user:
            return False
        
        await self.db.delete(user)
        await self.db.commit()
        return True
    
    async def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate a user"""
        user = await self.get_user_by_username(username)
        
        if not user:
            return None
        
        if not verify_password(password, user.hashed_password):
            return None
        
        if not user.is_active:
            return None
        
        # Update last login
        user.last_login = datetime.utcnow()
        await self.db.commit()
        
        return user
    
    async def count_users(self) -> int:
        """Count total number of users"""
        result = await self.db.execute(select(User))
        return len(list(result.scalars().all()))
