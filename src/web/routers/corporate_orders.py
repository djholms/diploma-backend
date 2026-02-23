"""
API router for corporate orders management.
Handles order creation, meal distribution, and statistics.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import date

from src.data.database import get_async_session
from src.web.dependencies import get_current_user, require_role
from src.data.models.user import User
from src.service.corporate_order_service import CorporateOrderService
from src.model.corporate_order import (
    CorporateOrderCreate, CorporateOrderUpdate, CorporateOrderResponse,
    CorporateOrderListResponse, CorporateOrderConfirm, CorporateOrderStatusUpdate,
    CorporateOrderStatus, MealDistributionCreate, MealDistributionResponse,
    MealDistributionListResponse, MealDistributionCancel,
    CorporateOrderStatistics, WeeklyOrderCreate, WeeklyOrderResponse
)

router = APIRouter(prefix="/corporate-orders", tags=["corporate-orders"])


# Order CRUD endpoints

@router.post("/", response_model=CorporateOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order_data: CorporateOrderCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Create new corporate order.
    Requires admin or manager role.
    """
    order = await CorporateOrderService.create_order(db, order_data, current_user.id)
    return order


@router.get("/", response_model=CorporateOrderListResponse)
async def list_orders(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of records"),
    status: Optional[CorporateOrderStatus] = Query(None, description="Filter by status"),
    order_date_from: Optional[date] = Query(None, description="Filter by order date from"),
    order_date_to: Optional[date] = Query(None, description="Filter by order date to"),
    organization_name: Optional[str] = Query(None, description="Filter by organization name"),
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """List all corporate orders with filtering"""
    orders, total = await CorporateOrderService.list_orders(
        db, 
        skip=skip, 
        limit=limit,
        status=status,
        order_date_from=order_date_from,
        order_date_to=order_date_to,
        organization_name=organization_name
    )
    
    page = skip // limit + 1 if limit > 0 else 1
    
    return {
        "orders": orders,
        "total": total,
        "page": page,
        "page_size": limit
    }


@router.get("/{order_id}", response_model=CorporateOrderResponse)
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Get order by ID"""
    order = await CorporateOrderService.get_order(db, order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order with ID {order_id} not found"
        )
    return order


@router.put("/{order_id}", response_model=CorporateOrderResponse)
async def update_order(
    order_id: int,
    order_data: CorporateOrderUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Update order (only DRAFT orders).
    Requires admin or manager role.
    """
    order = await CorporateOrderService.update_order(db, order_id, order_data)
    return order


@router.post("/{order_id}/confirm", response_model=CorporateOrderResponse)
async def confirm_order(
    order_id: int,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Confirm order (move from DRAFT to CONFIRMED).
    Requires admin or manager role.
    """
    order = await CorporateOrderService.confirm_order(db, order_id)
    return order


@router.put("/{order_id}/status", response_model=CorporateOrderResponse)
async def update_order_status(
    order_id: int,
    status_data: CorporateOrderStatusUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager", "cook"]))
):
    """
    Update order status.
    Requires admin, manager, or cook role.
    """
    order = await CorporateOrderService.update_order_status(
        db, order_id, status_data.status
    )
    return order


@router.post("/{order_id}/cancel", response_model=CorporateOrderResponse)
async def cancel_order(
    order_id: int,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Cancel order.
    Requires admin or manager role.
    """
    order = await CorporateOrderService.cancel_order(db, order_id)
    return order


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_order(
    order_id: int,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin"]))
):
    """
    Delete order (only DRAFT or CANCELLED).
    Requires admin role.
    """
    await CorporateOrderService.delete_order(db, order_id)
    return None


# Meal distribution endpoints

@router.post("/{order_id}/distributions", response_model=MealDistributionResponse, 
            status_code=status.HTTP_201_CREATED)
async def distribute_meal(
    order_id: int,
    distribution_data: MealDistributionCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager", "cashier"]))
):
    """
    Distribute meal to employee.
    Records meal pickup in electronic log.
    Requires admin, manager, or cashier role.
    """
    distribution = await CorporateOrderService.distribute_meal(
        db, order_id, distribution_data.employee_id, 
        current_user.id, distribution_data
    )
    return distribution


@router.get("/{order_id}/distributions", response_model=MealDistributionListResponse)
async def list_distributions(
    order_id: int,
    include_cancelled: bool = Query(False, description="Include cancelled distributions"),
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Get all meal distributions for an order"""
    distributions = await CorporateOrderService.get_distributions_for_order(
        db, order_id, include_cancelled=include_cancelled
    )
    
    return {
        "distributions": distributions,
        "total": len(distributions)
    }


@router.post("/distributions/{distribution_id}/cancel", response_model=MealDistributionResponse)
async def cancel_distribution(
    distribution_id: int,
    cancel_data: MealDistributionCancel,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager", "cashier"]))
):
    """
    Cancel meal distribution.
    Allows correction of mistakes.
    Requires admin, manager, or cashier role.
    """
    distribution = await CorporateOrderService.cancel_distribution(
        db, distribution_id, current_user.id, cancel_data.cancellation_reason
    )
    return distribution


# Statistics and reporting

@router.get("/statistics/summary", response_model=CorporateOrderStatistics)
async def get_order_statistics(
    date_from: Optional[date] = Query(None, description="Statistics from date"),
    date_to: Optional[date] = Query(None, description="Statistics to date"),
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Get corporate orders statistics.
    Requires admin or manager role.
    """
    stats = await CorporateOrderService.get_order_statistics(
        db, date_from=date_from, date_to=date_to
    )
    return stats


# Weekly orders

@router.post("/weekly", response_model=WeeklyOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_weekly_orders(
    weekly_data: WeeklyOrderCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Create orders for a full week (Monday to Friday).
    Uses the same menu items for all 5 days.
    Requires admin or manager role.
    """
    orders = await CorporateOrderService.create_weekly_orders(
        db, weekly_data, current_user.id
    )
    
    return {
        "created_orders": orders,
        "success_count": len(orders)
    }


# Additional utility endpoints

@router.get("/by-date/{order_date}", response_model=list[CorporateOrderResponse])
async def get_orders_by_date(
    order_date: date,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Get all orders for a specific date"""
    orders, _ = await CorporateOrderService.list_orders(
        db, 
        skip=0, 
        limit=1000,
        order_date_from=order_date,
        order_date_to=order_date
    )
    return orders


@router.get("/number/{order_number}", response_model=CorporateOrderResponse)
async def get_order_by_number(
    order_number: str,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Get order by order number"""
    order = await CorporateOrderService.get_order_by_number(db, order_number)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order with number '{order_number}' not found"
        )
    return order
