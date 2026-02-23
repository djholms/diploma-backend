"""Orders management router"""
from fastapi import APIRouter, Depends, Query, Body, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from datetime import date

from src.data.database import get_async_session
from src.web.dependencies import get_current_active_user, require_role
from src.service.order_service import OrderService
from src.model.order import (
    OrderCreate,
    OrderResponse,
    OrderDetailResponse,
    OrderStatusUpdate,
    PaymentCreate,
    PaymentResponse,
    ReceiptResponse
)
from src.data.models.user import User
from src.data.models.order import OrderStatus


router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order_data: OrderCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["cashier", "manager", "admin"]))
):
    """
    Create a new order (cashier/manager/admin only)
    
    The current user's ID will be recorded as the cashier.
    """
    order = await OrderService.create_order(
        db=db,
        order_data=order_data,
        user_id=current_user.id
    )
    
    # Build detailed response
    return OrderDetailResponse(
        id=order.id,
        order_number=order.order_number,
        cashier_id=order.cashier_id,
        cashier_name=order.cashier.username if order.cashier else None,
        status=order.status,
        subtotal=order.subtotal,
        discount_amount=order.discount_amount if order.discount_amount else 0,
        discount_reason=order.discount_reason,
        total_amount=order.total_amount,
        notes=order.notes,
        created_at=order.created_at,
        updated_at=order.updated_at,
        completed_at=order.completed_at,
        items=[
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "item_name": item.item_name,
                "item_price": item.item_price,
                "quantity": item.quantity,
                "subtotal": item.subtotal,
                "notes": item.notes,
                "created_at": item.created_at
            }
            for item in order.items
        ],
        payment_status=order.payment.payment_status if order.payment else None,
        payment_method=order.payment.payment_method if order.payment else None
    )


@router.get("", response_model=List[OrderResponse])
async def get_orders(
    status_filter: Optional[OrderStatus] = Query(None, description="Filter by order status"),
    date_from: Optional[date] = Query(None, description="Filter orders from this date"),
    date_to: Optional[date] = Query(None, description="Filter orders until this date"),
    user_id: Optional[int] = Query(None, description="Filter by cashier user ID"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get list of orders with optional filtering (authenticated users)
    
    Filters:
    - status_filter: Filter by order status
    - date_from: Filter orders created from this date
    - date_to: Filter orders created until this date
    - user_id: Filter by cashier user ID
    - skip: Pagination offset
    - limit: Maximum number of results
    """
    from datetime import datetime, time
    
    # Convert date to datetime if provided
    datetime_from = datetime.combine(date_from, time.min) if date_from else None
    datetime_to = datetime.combine(date_to, time.max) if date_to else None
    
    orders = await OrderService.get_orders(
        db=db,
        status_filter=status_filter,
        date_from=datetime_from,
        date_to=datetime_to,
        user_id=user_id,
        skip=skip,
        limit=limit
    )
    
    # Build response list
    return [
        OrderResponse(
            id=order.id,
            order_number=order.order_number,
            cashier_id=order.cashier_id,
            status=order.status,
            subtotal=order.subtotal,
            discount_amount=order.discount_amount if order.discount_amount else 0,
            discount_reason=order.discount_reason,
            total_amount=order.total_amount,
            notes=order.notes,
            created_at=order.created_at,
            updated_at=order.updated_at,
            completed_at=order.completed_at,
            items=[
                {
                    "id": item.id,
                    "menu_item_id": item.menu_item_id,
                    "item_name": item.item_name,
                    "item_price": item.item_price,
                    "quantity": item.quantity,
                    "subtotal": item.subtotal,
                    "notes": item.notes,
                    "created_at": item.created_at
                }
                for item in order.items
            ]
        )
        for order in orders
    ]


@router.get("/{order_id}", response_model=OrderDetailResponse)
async def get_order_by_id(
    order_id: int,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get order details by ID (authenticated users)
    
    Returns detailed information about the order including:
    - Order information
    - All order items
    - Cashier information
    - Payment information (if paid)
    """
    order = await OrderService.get_order_by_id(db=db, order_id=order_id)
    
    return OrderDetailResponse(
        id=order.id,
        order_number=order.order_number,
        cashier_id=order.cashier_id,
        cashier_name=order.cashier.username if order.cashier else None,
        status=order.status,
        subtotal=order.subtotal,
        discount_amount=order.discount_amount if order.discount_amount else 0,
        discount_reason=order.discount_reason,
        total_amount=order.total_amount,
        notes=order.notes,
        created_at=order.created_at,
        updated_at=order.updated_at,
        completed_at=order.completed_at,
        items=[
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "item_name": item.item_name,
                "item_price": item.item_price,
                "quantity": item.quantity,
                "subtotal": item.subtotal,
                "notes": item.notes,
                "created_at": item.created_at
            }
            for item in order.items
        ],
        payment_status=order.payment.payment_status if order.payment else None,
        payment_method=order.payment.payment_method if order.payment else None
    )


@router.get("/number/{order_number}", response_model=OrderDetailResponse)
async def get_order_by_number(
    order_number: str,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get order details by order number (authenticated users)
    
    Returns detailed information about the order including:
    - Order information
    - All order items
    - Cashier information
    - Payment information (if paid)
    """
    order = await OrderService.get_order_by_number(db=db, order_number=order_number)
    
    return OrderDetailResponse(
        id=order.id,
        order_number=order.order_number,
        cashier_id=order.cashier_id,
        cashier_name=order.cashier.username if order.cashier else None,
        status=order.status,
        subtotal=order.subtotal,
        discount_amount=order.discount_amount if order.discount_amount else 0,
        discount_reason=order.discount_reason,
        total_amount=order.total_amount,
        notes=order.notes,
        created_at=order.created_at,
        updated_at=order.updated_at,
        completed_at=order.completed_at,
        items=[
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "item_name": item.item_name,
                "item_price": item.item_price,
                "quantity": item.quantity,
                "subtotal": item.subtotal,
                "notes": item.notes,
                "created_at": item.created_at
            }
            for item in order.items
        ],
        payment_status=order.payment.payment_status if order.payment else None,
        payment_method=order.payment.payment_method if order.payment else None
    )


@router.put("/{order_id}/status", response_model=OrderDetailResponse)
async def update_order_status(
    order_id: int,
    status_update: OrderStatusUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["manager", "admin"]))
):
    """
    Update order status (manager/admin only)
    
    Valid status transitions:
    - PENDING → CONFIRMED, CANCELLED
    - CONFIRMED → PREPARING, CANCELLED
    - PREPARING → READY, CANCELLED
    - READY → COMPLETED, CANCELLED
    - COMPLETED → (terminal state)
    - CANCELLED → (terminal state)
    """
    order = await OrderService.update_order_status(
        db=db,
        order_id=order_id,
        new_status=status_update.status
    )
    
    return OrderDetailResponse(
        id=order.id,
        order_number=order.order_number,
        cashier_id=order.cashier_id,
        cashier_name=order.cashier.username if order.cashier else None,
        status=order.status,
        subtotal=order.subtotal,
        discount_amount=order.discount_amount if order.discount_amount else 0,
        discount_reason=order.discount_reason,
        total_amount=order.total_amount,
        notes=order.notes,
        created_at=order.created_at,
        updated_at=order.updated_at,
        completed_at=order.completed_at,
        items=[
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "item_name": item.item_name,
                "item_price": item.item_price,
                "quantity": item.quantity,
                "subtotal": item.subtotal,
                "notes": item.notes,
                "created_at": item.created_at
            }
            for item in order.items
        ],
        payment_status=order.payment.payment_status if order.payment else None,
        payment_method=order.payment.payment_method if order.payment else None
    )


@router.post("/{order_id}/payment", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(
    order_id: int,
    payment_data: PaymentCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["cashier", "manager", "admin"]))
):
    """
    Create payment for an order (cashier/manager/admin only)
    
    This endpoint processes payment and completes the order.
    
    Requirements:
    - Order must not be already completed or cancelled
    - Payment amount must match order total
    - For cash payments, amount_received is required
    - Change amount is calculated automatically for cash payments
    
    Upon successful payment:
    - Payment record is created with receipt number
    - Order status is updated to COMPLETED
    - Receipt can be retrieved using the receipt endpoint
    """
    # Get the order first to get the total amount
    order = await OrderService.get_order_by_id(db=db, order_id=order_id)
    
    # Validate payment amount matches order total
    if payment_data.amount_received is not None:
        # For cash payments
        if payment_data.amount_received < order.total_amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Received amount {payment_data.amount_received} is less than order total {order.total_amount}"
            )
    
    # Create payment with order total
    payment_data_dict = payment_data.model_dump()
    payment_data_dict['amount'] = order.total_amount
    
    # Create new PaymentCreate instance with the amount
    from src.model.order import PaymentCreate as PC
    payment_create = PC(
        payment_method=payment_data.payment_method,
        amount=order.total_amount,
        amount_received=payment_data.amount_received,
        notes=payment_data.notes if hasattr(payment_data, 'notes') else None
    )
    
    payment = await OrderService.create_payment(
        db=db,
        payment_data=payment_create,
        order_id=order_id
    )
    
    return PaymentResponse(
        id=payment.id,
        order_id=payment.order_id,
        payment_method=payment.payment_method,
        payment_status=payment.payment_status,
        amount=payment.amount,
        amount_received=payment.amount_received,
        change_amount=payment.change_amount,
        receipt_number=payment.receipt_number,
        created_at=payment.created_at,
        completed_at=payment.completed_at
    )


@router.get("/{order_id}/receipt", response_model=ReceiptResponse)
async def get_receipt(
    order_id: int,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get receipt for an order (authenticated users)
    
    Returns a formatted receipt with:
    - Receipt number
    - Order details
    - Itemized list of products
    - Payment information
    - Change amount (for cash payments)
    
    The order must have a completed payment to generate a receipt.
    """
    # Get the order to find the payment
    order = await OrderService.get_order_by_id(db=db, order_id=order_id)
    
    if not order.payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No payment found for this order. Payment must be completed before generating a receipt."
        )
    
    # Get the payment
    payment = order.payment
    
    # Generate receipt
    receipt = await OrderService.generate_receipt(db=db, payment_id=payment.id)
    
    return receipt
