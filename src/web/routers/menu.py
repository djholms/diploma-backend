from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from src.data.database import get_async_session
from src.web.dependencies import get_current_active_user, require_role
from src.service.menu_service import MenuService
from src.model.menu import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    MenuItemCreate,
    MenuItemUpdate,
    MenuItemResponse,
)
from src.data.models.user import User

router = APIRouter(prefix="/menu", tags=["Menu"])


# ============================================================================
# CATEGORY ENDPOINTS
# ============================================================================

@router.post(
    "/categories",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new category",
    description="Create a new menu category. Requires admin or manager role.",
)
async def create_category(
    category_data: CategoryCreate,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"])),
):
    """
    Create a new menu category.
    
    **Required permissions:** admin or manager role
    
    **Parameters:**
    - **name**: Category name (required)
    - **description**: Category description (optional)
    - **display_order**: Display order (optional, default: 0)
    - **is_active**: Whether category is active (optional, default: True)
    """
    category = await MenuService.create_category(session, category_data)
    return category


@router.get(
    "/categories",
    response_model=List[CategoryResponse],
    status_code=status.HTTP_200_OK,
    summary="Get all categories",
    description="Get list of all menu categories. Requires authentication.",
)
async def get_categories(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get list of all menu categories.
    
    **Required permissions:** authenticated user
    
    **Parameters:**
    - **skip**: Number of records to skip (pagination)
    - **limit**: Maximum number of records to return
    - **is_active**: Filter by active status (optional)
    """
    categories = await MenuService.get_categories(
        session=session,
        skip=skip, 
        limit=limit, 
        active_only=is_active if is_active is not None else False
    )
    return categories


@router.get(
    "/categories/{category_id}",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get category by ID",
    description="Get details of a specific category. Requires authentication.",
)
async def get_category(
    category_id: int,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get details of a specific category by ID.
    
    **Required permissions:** authenticated user
    
    **Parameters:**
    - **category_id**: ID of the category to retrieve
    """
    category = await MenuService.get_category_by_id(session, category_id)
    return category


@router.put(
    "/categories/{category_id}",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a category",
    description="Update an existing category. Requires admin or manager role.",
)
async def update_category(
    category_id: int,
    category_data: CategoryUpdate,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"])),
):
    """
    Update an existing category.
    
    **Required permissions:** admin or manager role
    
    **Parameters:**
    - **category_id**: ID of the category to update
    - **name**: New category name (optional)
    - **description**: New category description (optional)
    - **display_order**: New display order (optional)
    - **is_active**: New active status (optional)
    """
    category = await MenuService.update_category(session, category_id, category_data)
    return category


@router.delete(
    "/categories/{category_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a category",
    description="Delete a category. Requires admin or manager role.",
)
async def delete_category(
    category_id: int,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"])),
):
    """
    Delete a category.
    
    **Required permissions:** admin or manager role
    
    **Parameters:**
    - **category_id**: ID of the category to delete
    """
    await MenuService.delete_category(session, category_id)
    return {"message": f"Category {category_id} deleted successfully"}


# ============================================================================
# MENU ITEM ENDPOINTS
# ============================================================================

@router.post(
    "/items",
    response_model=MenuItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new menu item",
    description="Create a new menu item (dish). Requires admin or manager role.",
)
async def create_menu_item(
    item_data: MenuItemCreate,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"])),
):
    """
    Create a new menu item (dish).
    
    **Required permissions:** admin or manager role
    
    **Parameters:**
    - **name**: Item name (required)
    - **description**: Item description (optional)
    - **price**: Item price (required)
    - **category_id**: Category ID (required)
    - **image_url**: Image URL (optional)
    - **is_available**: Whether item is available (optional, default: True)
    - **preparation_time**: Preparation time in minutes (optional)
    - **calories**: Calorie count (optional)
    - **allergens**: List of allergens (optional)
    """
    item = await MenuService.create_menu_item(session, item_data)
    return item


@router.get(
    "/items",
    response_model=List[MenuItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Get all menu items",
    description="Get list of menu items with optional filtering. Requires authentication.",
)
async def get_menu_items(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    category_id: Optional[int] = Query(None, description="Filter by category ID"),
    is_available: Optional[bool] = Query(None, description="Filter by availability status"),
    min_price: Optional[float] = Query(None, ge=0, description="Minimum price filter"),
    max_price: Optional[float] = Query(None, ge=0, description="Maximum price filter"),
    search: Optional[str] = Query(None, description="Search in name and description"),
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get list of menu items with optional filtering.
    
    **Required permissions:** authenticated user
    
    **Parameters:**
    - **skip**: Number of records to skip (pagination)
    - **limit**: Maximum number of records to return
    - **category_id**: Filter by category ID (optional)
    - **is_available**: Filter by availability status (optional)
    - **min_price**: Minimum price filter (optional)
    - **max_price**: Maximum price filter (optional)
    - **search**: Search in name and description (optional)
    """
    items = await MenuService.get_menu_items(
        session=session,
        skip=skip,
        limit=limit,
        category_id=category_id,
        available_only=is_available if is_available is not None else False,
        search=search,
    )
    return items


@router.get(
    "/items/{item_id}",
    response_model=MenuItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Get menu item by ID",
    description="Get details of a specific menu item. Requires authentication.",
)
async def get_menu_item(
    item_id: int,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get details of a specific menu item by ID.
    
    **Required permissions:** authenticated user
    
    **Parameters:**
    - **item_id**: ID of the menu item to retrieve
    """
    item = await MenuService.get_menu_item_by_id(session, item_id)
    return item


@router.put(
    "/items/{item_id}",
    response_model=MenuItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a menu item",
    description="Update an existing menu item. Requires admin or manager role.",
)
async def update_menu_item(
    item_id: int,
    item_data: MenuItemUpdate,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"])),
):
    """
    Update an existing menu item.
    
    **Required permissions:** admin or manager role
    
    **Parameters:**
    - **item_id**: ID of the menu item to update
    - **name**: New item name (optional)
    - **description**: New item description (optional)
    - **price**: New item price (optional)
    - **category_id**: New category ID (optional)
    - **image_url**: New image URL (optional)
    - **is_available**: New availability status (optional)
    - **preparation_time**: New preparation time (optional)
    - **calories**: New calorie count (optional)
    - **allergens**: New allergens list (optional)
    """
    item = await MenuService.update_menu_item(session, item_id, item_data)
    return item


@router.delete(
    "/items/{item_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a menu item",
    description="Delete a menu item. Requires admin or manager role.",
)
async def delete_menu_item(
    item_id: int,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"])),
):
    """
    Delete a menu item.
    
    **Required permissions:** admin or manager role
    
    **Parameters:**
    - **item_id**: ID of the menu item to delete
    """
    await MenuService.delete_menu_item(session, item_id)
    return {"message": f"Menu item {item_id} deleted successfully"}
