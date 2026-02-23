"""Pydantic schemas for menu and categories"""
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


# Category Schemas
class CategoryBase(BaseModel):
    """Base category schema"""
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    display_order: int = Field(default=0, ge=0)
    is_active: bool = Field(default=True)


class CategoryCreate(CategoryBase):
    """Schema for creating a category"""
    pass


class CategoryUpdate(BaseModel):
    """Schema for updating a category"""
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    display_order: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None


class CategoryResponse(CategoryBase):
    """Schema for category response"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class CategoryWithItems(CategoryResponse):
    """Category with menu items count"""
    items_count: int = 0
    
    model_config = ConfigDict(from_attributes=True)


# MenuItem Schemas
class MenuItemBase(BaseModel):
    """Base menu item schema"""
    category_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None
    price: Decimal = Field(..., gt=0, decimal_places=2)
    image_url: Optional[str] = Field(None, max_length=500)
    is_available: bool = Field(default=True)
    availability_note: Optional[str] = Field(None, max_length=255)
    display_order: int = Field(default=0, ge=0)
    is_featured: bool = Field(default=False)
    preparation_time: Optional[int] = Field(None, gt=0, description="Minutes")
    calories: Optional[int] = Field(None, ge=0)


class MenuItemCreate(MenuItemBase):
    """Schema for creating a menu item"""
    pass


class MenuItemUpdate(BaseModel):
    """Schema for updating a menu item"""
    category_id: Optional[int] = Field(None, gt=0)
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = None
    price: Optional[Decimal] = Field(None, gt=0, decimal_places=2)
    image_url: Optional[str] = Field(None, max_length=500)
    is_available: Optional[bool] = None
    availability_note: Optional[str] = Field(None, max_length=255)
    display_order: Optional[int] = Field(None, ge=0)
    is_featured: Optional[bool] = None
    preparation_time: Optional[int] = Field(None, gt=0)
    calories: Optional[int] = Field(None, ge=0)


class MenuItemResponse(MenuItemBase):
    """Schema for menu item response"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class MenuItemWithCategory(MenuItemResponse):
    """Menu item with category details"""
    category_name: str
    
    model_config = ConfigDict(from_attributes=True)
