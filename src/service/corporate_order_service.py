"""
Corporate order service for managing meal pre-orders.
Handles order creation, meal distribution, and statistics.
"""
from datetime import datetime, date, timedelta
from typing import Optional
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from src.data.models.corporate_order import (
    CorporateOrder, CorporateOrderItem, MealDistribution, CorporateOrderStatus
)
from src.data.models.employee import Employee
from src.data.models.menu import MenuItem
from src.model.corporate_order import (
    CorporateOrderCreate, CorporateOrderUpdate, CorporateOrderItemBase,
    MealDistributionCreate, WeeklyOrderCreate
)


class CorporateOrderService:
    """Service for corporate order management"""

    @staticmethod
    def _generate_order_number(order_date: date) -> str:
        """Generate unique order number"""
        import uuid
        date_str = order_date.strftime("%Y%m%d")
        unique_id = uuid.uuid4().hex[:6].upper()
        return f"CORP-{date_str}-{unique_id}"

    @staticmethod
    async def create_order(
        db: AsyncSession,
        order_data: CorporateOrderCreate,
        user_id: int
    ) -> CorporateOrder:
        """
        Create new corporate order.
        Calculates totals based on menu items.
        """
        # Validate menu items exist and are available
        menu_item_ids = [item.menu_item_id for item in order_data.items]
        result = await db.execute(
            select(MenuItem).where(MenuItem.id.in_(menu_item_ids))
        )
        menu_items = {item.id: item for item in result.scalars().all()}

        # Check all items exist
        missing_ids = set(menu_item_ids) - set(menu_items.keys())
        if missing_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Menu items not found: {missing_ids}"
            )

        # Check all items are available
        unavailable = [
            item_id for item_id in menu_item_ids 
            if not menu_items[item_id].is_available
        ]
        if unavailable:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Menu items not available: {unavailable}"
            )

        # Create order
        order = CorporateOrder(
            order_number=CorporateOrderService._generate_order_number(order_data.order_date),
            order_date=order_data.order_date,
            organization_name=order_data.organization_name,
            contact_person=order_data.contact_person,
            contact_phone=order_data.contact_phone,
            notes=order_data.notes,
            status=CorporateOrderStatus.DRAFT,
            created_by_id=user_id,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        # Add order items
        total_portions = 0
        total_amount = Decimal("0.00")

        for item_data in order_data.items:
            menu_item = menu_items[item_data.menu_item_id]
            subtotal = menu_item.price * item_data.quantity

            order_item = CorporateOrderItem(
                menu_item_id=menu_item.id,
                item_name=menu_item.name,
                item_price=menu_item.price,
                quantity=item_data.quantity,
                subtotal=subtotal,
                created_at=datetime.utcnow()
            )
            order.items.append(order_item)

            total_portions += item_data.quantity
            total_amount += subtotal

        order.total_portions = total_portions
        order.total_amount = total_amount

        db.add(order)
        await db.commit()
        await db.refresh(order, ["items"])
        return order

    @staticmethod
    async def get_order(db: AsyncSession, order_id: int) -> Optional[CorporateOrder]:
        """Get order by ID with items"""
        result = await db.execute(
            select(CorporateOrder)
            .options(selectinload(CorporateOrder.items))
            .where(CorporateOrder.id == order_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_order_by_number(db: AsyncSession, order_number: str) -> Optional[CorporateOrder]:
        """Get order by order number"""
        result = await db.execute(
            select(CorporateOrder)
            .options(selectinload(CorporateOrder.items))
            .where(CorporateOrder.order_number == order_number)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_orders(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        status: Optional[CorporateOrderStatus] = None,
        order_date_from: Optional[date] = None,
        order_date_to: Optional[date] = None,
        organization_name: Optional[str] = None
    ) -> tuple[list[CorporateOrder], int]:
        """
        List orders with filtering.
        Returns (orders, total_count).
        """
        query = select(CorporateOrder).options(selectinload(CorporateOrder.items))

        # Apply filters
        filters = []
        if status:
            filters.append(CorporateOrder.status == status)
        if order_date_from:
            filters.append(CorporateOrder.order_date >= order_date_from)
        if order_date_to:
            filters.append(CorporateOrder.order_date <= order_date_to)
        if organization_name:
            filters.append(CorporateOrder.organization_name.ilike(f"%{organization_name}%"))

        if filters:
            query = query.where(and_(*filters))

        # Get total count
        count_query = select(func.count()).select_from(CorporateOrder)
        if filters:
            count_query = count_query.where(and_(*filters))
        total_result = await db.execute(count_query)
        total = total_result.scalar_one()

        # Get paginated results
        query = query.offset(skip).limit(limit).order_by(CorporateOrder.order_date.desc())
        result = await db.execute(query)
        orders = result.scalars().all()

        return list(orders), total

    @staticmethod
    async def update_order(
        db: AsyncSession,
        order_id: int,
        order_data: CorporateOrderUpdate
    ) -> CorporateOrder:
        """Update order (only if in DRAFT status)"""
        order = await CorporateOrderService.get_order(db, order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order with ID {order_id} not found"
            )

        if order.status != CorporateOrderStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only update orders in DRAFT status"
            )

        # Update basic fields
        update_data = order_data.model_dump(exclude_unset=True, exclude={"items"})
        for field, value in update_data.items():
            setattr(order, field, value)

        # Update items if provided
        if order_data.items is not None:
            # Delete existing items
            for item in order.items:
                await db.delete(item)
            await db.flush()

            # Validate new menu items
            menu_item_ids = [item.menu_item_id for item in order_data.items]
            result = await db.execute(
                select(MenuItem).where(MenuItem.id.in_(menu_item_ids))
            )
            menu_items = {item.id: item for item in result.scalars().all()}

            missing_ids = set(menu_item_ids) - set(menu_items.keys())
            if missing_ids:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Menu items not found: {missing_ids}"
                )

            # Add new items
            total_portions = 0
            total_amount = Decimal("0.00")

            for item_data in order_data.items:
                menu_item = menu_items[item_data.menu_item_id]
                subtotal = menu_item.price * item_data.quantity

                order_item = CorporateOrderItem(
                    corporate_order_id=order.id,
                    menu_item_id=menu_item.id,
                    item_name=menu_item.name,
                    item_price=menu_item.price,
                    quantity=item_data.quantity,
                    subtotal=subtotal,
                    created_at=datetime.utcnow()
                )
                db.add(order_item)

                total_portions += item_data.quantity
                total_amount += subtotal

            order.total_portions = total_portions
            order.total_amount = total_amount

        order.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(order, ["items"])
        return order

    @staticmethod
    async def confirm_order(db: AsyncSession, order_id: int) -> CorporateOrder:
        """Confirm order (move from DRAFT to CONFIRMED)"""
        order = await CorporateOrderService.get_order(db, order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order with ID {order_id} not found"
            )

        if order.status != CorporateOrderStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only confirm orders in DRAFT status"
            )

        order.status = CorporateOrderStatus.CONFIRMED
        order.confirmed_at = datetime.utcnow()
        order.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(order, ["items"])
        return order

    @staticmethod
    async def update_order_status(
        db: AsyncSession,
        order_id: int,
        new_status: CorporateOrderStatus
    ) -> CorporateOrder:
        """Update order status"""
        order = await CorporateOrderService.get_order(db, order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order with ID {order_id} not found"
            )

        order.status = new_status
        order.updated_at = datetime.utcnow()

        if new_status == CorporateOrderStatus.COMPLETED:
            order.completed_at = datetime.utcnow()

        await db.commit()
        await db.refresh(order, ["items"])
        return order

    @staticmethod
    async def cancel_order(db: AsyncSession, order_id: int) -> CorporateOrder:
        """Cancel order"""
        return await CorporateOrderService.update_order_status(
            db, order_id, CorporateOrderStatus.CANCELLED
        )

    @staticmethod
    async def delete_order(db: AsyncSession, order_id: int) -> None:
        """Delete order (hard delete, only if DRAFT or CANCELLED)"""
        order = await CorporateOrderService.get_order(db, order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order with ID {order_id} not found"
            )

        if order.status not in [CorporateOrderStatus.DRAFT, CorporateOrderStatus.CANCELLED]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only delete orders in DRAFT or CANCELLED status"
            )

        await db.delete(order)
        await db.commit()

    # Meal distribution methods

    @staticmethod
    async def distribute_meal(
        db: AsyncSession,
        order_id: int,
        employee_id: int,
        user_id: int,
        distribution_data: MealDistributionCreate
    ) -> MealDistribution:
        """
        Distribute meal to employee.
        Checks for duplicates and validates order status.
        """
        # Validate order exists and is ready
        order = await CorporateOrderService.get_order(db, order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order with ID {order_id} not found"
            )

        if order.status not in [CorporateOrderStatus.READY, CorporateOrderStatus.COMPLETED]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Order must be in READY or COMPLETED status. Current: {order.status}"
            )

        # Validate employee exists and is active
        result = await db.execute(select(Employee).where(Employee.id == employee_id))
        employee = result.scalar_one_or_none()
        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Employee with ID {employee_id} not found"
            )

        if not employee.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Employee is inactive"
            )

        # Check for existing distribution (prevent duplicates)
        result = await db.execute(
            select(MealDistribution).where(
                and_(
                    MealDistribution.corporate_order_id == order_id,
                    MealDistribution.employee_id == employee_id,
                    MealDistribution.is_cancelled == False
                )
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Meal already distributed to this employee for this order"
            )

        # Create distribution
        distribution = MealDistribution(
            corporate_order_id=order_id,
            employee_id=employee_id,
            distributed_at=datetime.utcnow(),
            distributed_by_id=user_id,
            verification_method=distribution_data.verification_method,
            notes=distribution_data.notes,
            is_cancelled=False
        )

        db.add(distribution)
        await db.commit()
        await db.refresh(distribution)
        return distribution

    @staticmethod
    async def cancel_distribution(
        db: AsyncSession,
        distribution_id: int,
        user_id: int,
        reason: str
    ) -> MealDistribution:
        """Cancel meal distribution"""
        result = await db.execute(
            select(MealDistribution).where(MealDistribution.id == distribution_id)
        )
        distribution = result.scalar_one_or_none()
        if not distribution:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Distribution with ID {distribution_id} not found"
            )

        if distribution.is_cancelled:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Distribution already cancelled"
            )

        distribution.is_cancelled = True
        distribution.cancelled_at = datetime.utcnow()
        distribution.cancelled_by_id = user_id
        distribution.cancellation_reason = reason

        await db.commit()
        await db.refresh(distribution)
        return distribution

    @staticmethod
    async def get_distributions_for_order(
        db: AsyncSession,
        order_id: int,
        include_cancelled: bool = False
    ) -> list[MealDistribution]:
        """Get all meal distributions for an order"""
        query = select(MealDistribution).where(
            MealDistribution.corporate_order_id == order_id
        )

        if not include_cancelled:
            query = query.where(MealDistribution.is_cancelled == False)

        query = query.order_by(MealDistribution.distributed_at.desc())
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def get_order_statistics(
        db: AsyncSession,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None
    ) -> dict:
        """Get statistics for corporate orders"""
        filters = []
        if date_from:
            filters.append(CorporateOrder.order_date >= date_from)
        if date_to:
            filters.append(CorporateOrder.order_date <= date_to)

        # Total orders
        query = select(func.count(CorporateOrder.id))
        if filters:
            query = query.where(and_(*filters))
        result = await db.execute(query)
        total_orders = result.scalar_one()

        # Total portions and amount
        query = select(
            func.sum(CorporateOrder.total_portions),
            func.sum(CorporateOrder.total_amount)
        )
        if filters:
            query = query.where(and_(*filters))
        result = await db.execute(query)
        row = result.one()
        total_portions = row[0] or 0
        total_amount = row[1] or Decimal("0.00")

        # Orders by status
        query = select(CorporateOrder.status, func.count(CorporateOrder.id))
        if filters:
            query = query.where(and_(*filters))
        query = query.group_by(CorporateOrder.status)
        result = await db.execute(query)
        orders_by_status = {status: count for status, count in result.all()}

        # Distributed meals
        dist_query = select(func.count(MealDistribution.id)).where(
            MealDistribution.is_cancelled == False
        )
        if filters:
            dist_query = dist_query.join(CorporateOrder).where(and_(*filters))
        result = await db.execute(dist_query)
        distributed_meals = result.scalar_one()

        return {
            "total_orders": total_orders,
            "total_portions": total_portions,
            "total_amount": float(total_amount),
            "orders_by_status": orders_by_status,
            "distributed_meals": distributed_meals,
            "pending_distributions": total_portions - distributed_meals
        }

    @staticmethod
    async def create_weekly_orders(
        db: AsyncSession,
        weekly_data: WeeklyOrderCreate,
        user_id: int
    ) -> list[CorporateOrder]:
        """
        Create orders for a full week (Monday to Friday).
        Uses the same menu items for all days.
        """
        created_orders = []
        current_date = weekly_data.start_date

        # Create 5 orders (Mon-Fri)
        for day in range(5):
            order_date = current_date + timedelta(days=day)

            # Create order data
            order_data = CorporateOrderCreate(
                order_date=order_date,
                organization_name=weekly_data.organization_name,
                contact_person=weekly_data.contact_person,
                contact_phone=weekly_data.contact_phone,
                notes=weekly_data.notes,
                items=weekly_data.items
            )

            # Create order
            order = await CorporateOrderService.create_order(db, order_data, user_id)
            created_orders.append(order)

        return created_orders
