"""
Order Service
Handles business logic for orders, order items, and payments
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload, joinedload
from fastapi import HTTPException, status
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
import random
import string

from src.data.models.order import Order, OrderItem, Payment, OrderStatus, PaymentMethod, PaymentStatus
from src.data.models.menu import MenuItem
from src.data.models.user import User
from src.model.order import OrderCreate, OrderUpdate, PaymentCreate, ReceiptResponse, OrderItemResponse
from src.config import settings


class OrderService:
    """Service for managing orders and payments"""

    @staticmethod
    def _generate_order_number() -> str:
        """Generate unique order number"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_suffix = ''.join(random.choices(string.digits, k=4))
        return f"ORD-{timestamp}-{random_suffix}"

    @staticmethod
    def _generate_receipt_number() -> str:
        """Generate unique receipt number"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_suffix = ''.join(random.choices(string.digits, k=4))
        return f"RCP-{timestamp}-{random_suffix}"

    @staticmethod
    async def create_order(
        db: AsyncSession,
        order_data: OrderCreate,
        user_id: int
    ) -> Order:
        """
        Create a new order with items
        
        Args:
            db: Database session
            order_data: Order creation data
            user_id: ID of the user creating the order
            
        Returns:
            Created order with items
            
        Raises:
            HTTPException: If menu items not found or validation fails
        """
        # Validate that we have items
        if not order_data.items or len(order_data.items) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Order must contain at least one item"
            )

        # Fetch all menu items
        menu_item_ids = [item.menu_item_id for item in order_data.items]
        result = await db.execute(
            select(MenuItem).where(MenuItem.id.in_(menu_item_ids))
        )
        menu_items = {item.id: item for item in result.scalars().all()}

        # Validate all menu items exist and are available
        for item_data in order_data.items:
            if item_data.menu_item_id not in menu_items:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Menu item with id {item_data.menu_item_id} not found"
                )
            
            menu_item = menu_items[item_data.menu_item_id]
            if not menu_item.is_available:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Menu item '{menu_item.name}' is not available"
                )

        # Create order
        order = Order(
            order_number=OrderService._generate_order_number(),
            cashier_id=user_id,
            status=OrderStatus.PENDING,
            notes=order_data.notes,
            subtotal=Decimal('0.00'),
            discount_amount=order_data.discount_amount,
            discount_reason=order_data.discount_reason,
            total_amount=Decimal('0.00'),  # Will be calculated after items
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.add(order)
        await db.flush()  # Get order.id

        # Create order items with price snapshot
        subtotal = Decimal('0.00')
        for item_data in order_data.items:
            menu_item = menu_items[item_data.menu_item_id]
            
            # Create order item with snapshot of current price and name
            order_item = OrderItem(
                order_id=order.id,
                menu_item_id=menu_item.id,
                quantity=item_data.quantity,
                item_price=menu_item.price,
                item_name=menu_item.name,
                subtotal=menu_item.price * item_data.quantity,
                notes=item_data.notes
            )
            
            db.add(order_item)
            subtotal += menu_item.price * item_data.quantity

        # Calculate totals
        order.subtotal = subtotal
        order.total_amount = subtotal - order.discount_amount

        await db.commit()
        await db.refresh(order)
        
        # Load relationships
        result = await db.execute(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.menu_item),
                selectinload(Order.cashier),
                selectinload(Order.payment)
            )
            .where(Order.id == order.id)
        )
        return result.scalar_one()

    @staticmethod
    async def get_orders(
        db: AsyncSession,
        status_filter: Optional[OrderStatus] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        user_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Order]:
        """
        Get list of orders with filtering
        
        Args:
            db: Database session
            status_filter: Filter by order status
            date_from: Filter orders from this date
            date_to: Filter orders until this date
            user_id: Filter by user ID
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of orders
        """
        query = select(Order).options(
            selectinload(Order.items).selectinload(OrderItem.menu_item),
            selectinload(Order.cashier),
            selectinload(Order.payment)
        )

        # Apply filters
        if status_filter:
            query = query.where(Order.status == status_filter)
        
        if date_from:
            query = query.where(Order.created_at >= date_from)
        
        if date_to:
            query = query.where(Order.created_at <= date_to)
        
        if user_id:
            query = query.where(Order.cashier_id == user_id)

        # Order by created_at descending (newest first)
        query = query.order_by(Order.created_at.desc())
        
        # Apply pagination
        query = query.offset(skip).limit(limit)

        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def get_order_by_id(db: AsyncSession, order_id: int) -> Order:
        """
        Get order by ID
        
        Args:
            db: Database session
            order_id: Order ID
            
        Returns:
            Order with all relationships loaded
            
        Raises:
            HTTPException: If order not found
        """
        result = await db.execute(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.menu_item),
                selectinload(Order.cashier),
                selectinload(Order.payment)
            )
            .where(Order.id == order_id)
        )
        order = result.scalar_one_or_none()
        
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order with id {order_id} not found"
            )
        
        return order

    @staticmethod
    async def get_order_by_number(db: AsyncSession, order_number: str) -> Order:
        """
        Get order by order number
        
        Args:
            db: Database session
            order_number: Order number
            
        Returns:
            Order with all relationships loaded
            
        Raises:
            HTTPException: If order not found
        """
        result = await db.execute(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.menu_item),
                selectinload(Order.cashier),
                selectinload(Order.payment)
            )
            .where(Order.order_number == order_number)
        )
        order = result.scalar_one_or_none()
        
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order with number {order_number} not found"
            )
        
        return order

    @staticmethod
    async def update_order_status(
        db: AsyncSession,
        order_id: int,
        new_status: OrderStatus
    ) -> Order:
        """
        Update order status
        
        Args:
            db: Database session
            order_id: Order ID
            new_status: New status for the order
            
        Returns:
            Updated order
            
        Raises:
            HTTPException: If order not found or invalid status transition
        """
        order = await OrderService.get_order_by_id(db, order_id)

        # Validate status transition
        valid_transitions = {
            OrderStatus.PENDING: [OrderStatus.CONFIRMED, OrderStatus.CANCELLED],
            OrderStatus.CONFIRMED: [OrderStatus.PREPARING, OrderStatus.CANCELLED],
            OrderStatus.PREPARING: [OrderStatus.READY, OrderStatus.CANCELLED],
            OrderStatus.READY: [OrderStatus.COMPLETED, OrderStatus.CANCELLED],
            OrderStatus.COMPLETED: [],  # Terminal state
            OrderStatus.CANCELLED: []   # Terminal state
        }

        if new_status not in valid_transitions.get(order.status, []):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot transition from {order.status.value} to {new_status.value}"
            )

        # Update status
        order.status = new_status
        order.updated_at = datetime.utcnow()

        # Set completion time if order is completed
        if new_status == OrderStatus.COMPLETED:
            order.completed_at = datetime.utcnow()

        await db.commit()
        await db.refresh(order)

        # Reload with relationships
        return await OrderService.get_order_by_id(db, order.id)

    @staticmethod
    async def create_payment(
        db: AsyncSession,
        payment_data: PaymentCreate,
        order_id: int
    ) -> Payment:
        """
        Create payment for an order
        
        Args:
            db: Database session
            payment_data: Payment creation data
            order_id: Order ID
            
        Returns:
            Created payment
            
        Raises:
            HTTPException: If order not found, already paid, or validation fails
        """
        # Get order
        order = await OrderService.get_order_by_id(db, order_id)

        # Check if payment already exists
        if order.payment is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Payment already exists for this order"
            )

        # Check if order is already completed
        if order.status == OrderStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Order is already completed"
            )

        # Check if order is cancelled
        if order.status == OrderStatus.CANCELLED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot create payment for cancelled order"
            )

        # For CASH payment, validate amount_received
        change_amount = Decimal('0.00')
        if payment_data.payment_method == PaymentMethod.CASH:
            if not payment_data.amount_received:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="amount_received is required for CASH payment"
                )
            
            if payment_data.amount_received < order.total_amount:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Received amount {payment_data.amount_received} is less than order total {order.total_amount}"
                )
            
            change_amount = payment_data.amount_received - order.total_amount
        else:
            # For non-CASH payments, amount_received should be None or equal to order total
            if payment_data.amount_received and payment_data.amount_received != order.total_amount:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"For {payment_data.payment_method.value} payment, amount_received should be None or equal to order total"
                )

        # Create payment
        payment = Payment(
            order_id=order.id,
            amount=order.total_amount,
            payment_method=payment_data.payment_method,
            amount_received=payment_data.amount_received,
            change_amount=change_amount,
            receipt_number=OrderService._generate_receipt_number(),
            payment_status=PaymentStatus.COMPLETED,
            completed_at=datetime.utcnow()
        )

        db.add(payment)

        # Update order status to COMPLETED
        order.status = OrderStatus.COMPLETED
        order.completed_at = datetime.utcnow()
        order.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(payment)
        
        # Load payment with order relationship
        result = await db.execute(
            select(Payment)
            .options(joinedload(Payment.order))
            .where(Payment.id == payment.id)
        )
        return result.scalar_one()

    @staticmethod
    async def generate_receipt(
        db: AsyncSession,
        payment_id: int
    ) -> ReceiptResponse:
        """
        Generate receipt data for a payment
        
        Args:
            db: Database session
            payment_id: Payment ID
            
        Returns:
            Receipt response data
            
        Raises:
            HTTPException: If payment not found
        """
        # Get payment with order and items
        result = await db.execute(
            select(Payment)
            .options(
                joinedload(Payment.order).selectinload(Order.items).selectinload(OrderItem.menu_item),
                joinedload(Payment.order).selectinload(Order.cashier)
            )
            .where(Payment.id == payment_id)
        )
        payment = result.scalar_one_or_none()

        if not payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Payment with id {payment_id} not found"
            )

        order = payment.order

        # Build receipt data
        receipt = ReceiptResponse(
            receipt_number=payment.receipt_number,
            order_number=order.order_number,
            establishment_name="McDonald's",
            date=payment.completed_at if payment.completed_at else payment.created_at,
            cashier_name=order.cashier.username if order.cashier else "Unknown",
            items=[
                OrderItemResponse(
                    id=item.id,
                    menu_item_id=item.menu_item_id,
                    item_name=item.item_name,
                    quantity=item.quantity,
                    item_price=item.item_price,
                    subtotal=item.subtotal,
                    notes=item.notes,
                    created_at=item.created_at
                )
                for item in order.items
            ],
            subtotal=order.subtotal,
            discount_amount=order.discount_amount,
            total_amount=order.total_amount,
            payment_method=payment.payment_method,
            amount_received=payment.amount_received,
            change_amount=payment.change_amount
        )

        return receipt
