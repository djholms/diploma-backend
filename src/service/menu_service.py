"""Menu service for business logic"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status
from typing import List, Optional

from src.data.models.menu import Category, MenuItem
from src.model.menu import (
    CategoryCreate, CategoryUpdate, CategoryResponse,
    MenuItemCreate, MenuItemUpdate, MenuItemResponse
)


class MenuService:
    """Service for menu and category operations"""
    
    @staticmethod
    async def create_category(
        session: AsyncSession,
        category_data: CategoryCreate
    ) -> Category:
        """Create a new category"""
        # Check if category with this name already exists
        result = await session.execute(
            select(Category).where(Category.name == category_data.name)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category with name '{category_data.name}' already exists"
            )
        
        category = Category(**category_data.model_dump())
        session.add(category)
        await session.commit()
        await session.refresh(category)
        return category
    
    @staticmethod
    async def get_categories(
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = False
    ) -> List[Category]:
        """Get list of categories"""
        query = select(Category)
        
        if active_only:
            query = query.where(Category.is_active == True)
        
        query = query.order_by(Category.display_order, Category.name)
        query = query.offset(skip).limit(limit)
        
        result = await session.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def get_category_by_id(
        session: AsyncSession,
        category_id: int
    ) -> Category:
        """Get category by ID"""
        result = await session.execute(
            select(Category).where(Category.id == category_id)
        )
        category = result.scalar_one_or_none()
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Category with id {category_id} not found"
            )
        
        return category
    
    @staticmethod
    async def update_category(
        session: AsyncSession,
        category_id: int,
        category_data: CategoryUpdate
    ) -> Category:
        """Update category"""
        category = await MenuService.get_category_by_id(session, category_id)
        
        # Check name uniqueness if changing name
        if category_data.name and category_data.name != category.name:
            result = await session.execute(
                select(Category).where(Category.name == category_data.name)
            )
            if result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Category with name '{category_data.name}' already exists"
                )
        
        update_data = category_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(category, field, value)
        
        await session.commit()
        await session.refresh(category)
        return category
    
    @staticmethod
    async def delete_category(
        session: AsyncSession,
        category_id: int
    ) -> None:
        """Delete category"""
        category = await MenuService.get_category_by_id(session, category_id)
        
        # Check if category has menu items
        result = await session.execute(
            select(func.count(MenuItem.id)).where(MenuItem.category_id == category_id)
        )
        items_count = result.scalar()
        
        if items_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete category with {items_count} menu items"
            )
        
        await session.delete(category)
        await session.commit()
    
    # Menu Item methods
    @staticmethod
    async def create_menu_item(
        session: AsyncSession,
        item_data: MenuItemCreate
    ) -> MenuItem:
        """Create a new menu item"""
        # Verify category exists
        await MenuService.get_category_by_id(session, item_data.category_id)
        
        menu_item = MenuItem(**item_data.model_dump())
        session.add(menu_item)
        await session.commit()
        await session.refresh(menu_item)
        return menu_item
    
    @staticmethod
    async def get_menu_items(
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        category_id: Optional[int] = None,
        available_only: bool = False,
        search: Optional[str] = None
    ) -> List[MenuItem]:
        """Get list of menu items"""
        query = select(MenuItem).options(selectinload(MenuItem.category))
        
        if category_id:
            query = query.where(MenuItem.category_id == category_id)
        
        if available_only:
            query = query.where(MenuItem.is_available == True)
        
        if search:
            query = query.where(MenuItem.name.ilike(f"%{search}%"))
        
        query = query.order_by(MenuItem.display_order, MenuItem.name)
        query = query.offset(skip).limit(limit)
        
        result = await session.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def get_menu_item_by_id(
        session: AsyncSession,
        item_id: int
    ) -> MenuItem:
        """Get menu item by ID"""
        result = await session.execute(
            select(MenuItem)
            .options(selectinload(MenuItem.category))
            .where(MenuItem.id == item_id)
        )
        menu_item = result.scalar_one_or_none()
        
        if not menu_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Menu item with id {item_id} not found"
            )
        
        return menu_item
    
    @staticmethod
    async def update_menu_item(
        session: AsyncSession,
        item_id: int,
        item_data: MenuItemUpdate
    ) -> MenuItem:
        """Update menu item"""
        menu_item = await MenuService.get_menu_item_by_id(session, item_id)
        
        # Verify new category if changing
        if item_data.category_id and item_data.category_id != menu_item.category_id:
            await MenuService.get_category_by_id(session, item_data.category_id)
        
        update_data = item_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(menu_item, field, value)
        
        await session.commit()
        await session.refresh(menu_item)
        return menu_item
    
    @staticmethod
    async def delete_menu_item(
        session: AsyncSession,
        item_id: int
    ) -> None:
        """Delete menu item"""
        menu_item = await MenuService.get_menu_item_by_id(session, item_id)
        await session.delete(menu_item)
        await session.commit()
