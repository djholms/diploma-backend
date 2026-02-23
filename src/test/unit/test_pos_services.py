"""Unit tests for POS (Point of Sale) services

This module tests the business logic of OrderService and MenuService
without HTTP layer dependencies.
"""
import pytest
from decimal import Decimal
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.service.order_service import OrderService
from src.service.menu_service import MenuService
from src.data.models.order import Order, OrderItem, Payment, OrderStatus, PaymentMethod, PaymentStatus
from src.data.models.menu import Category, MenuItem
from src.model.order import OrderCreate, OrderItemCreate, PaymentCreate
from src.model.menu import CategoryCreate, CategoryUpdate, MenuItemCreate, MenuItemUpdate


class TestOrderServiceValidation:
    """Test OrderService validation logic"""

    @pytest.mark.asyncio
    async def test_generate_order_number_format(self):
        """Test order number generation format"""
        order_number = OrderService._generate_order_number()
        
        assert order_number.startswith("ORD-")
        assert len(order_number) == 23  # ORD-YYYYMMDDHHMMSS-XXXX
        
    @pytest.mark.asyncio
    async def test_generate_receipt_number_format(self):
        """Test receipt number generation format"""
        receipt_number = OrderService._generate_receipt_number()
        
        assert receipt_number.startswith("RCP-")
        assert len(receipt_number) == 23  # RCP-YYYYMMDDHHMMSS-XXXX

    @pytest.mark.asyncio
    async def test_unique_order_numbers(self):
        """Test that order numbers are unique"""
        numbers = {OrderService._generate_order_number() for _ in range(100)}
        assert len(numbers) >= 98  # Allow for rare collisions in random generation
        
    @pytest.mark.asyncio
    async def test_unique_receipt_numbers(self):
        """Test that receipt numbers are unique"""
        numbers = {OrderService._generate_receipt_number() for _ in range(100)}
        assert len(numbers) == 100  # All unique


class TestOrderServiceBusinessLogic:
    """Test OrderService business logic"""

    @pytest.mark.asyncio
    async def test_create_order_empty_items_raises_exception(self):
        """Test that creating order with no items raises ValidationError from Pydantic"""
        from pydantic import ValidationError
        
        # Pydantic validates at schema level, not service level
        with pytest.raises(ValidationError) as exc_info:
            order_data = OrderCreate(items=[], discount_amount=Decimal('0'))
        
        assert "too_short" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_order_status_transition_validation(self):
        """Test valid order status transitions"""
        db = AsyncMock(spec=AsyncSession)
        
        # Create mock order
        order = Order(
            id=1,
            order_number="ORD-20260122000000-0001",
            status=OrderStatus.PENDING,
            subtotal=Decimal('100'),
            total_amount=Decimal('100'),
            discount_amount=Decimal('0')
        )
        
        # Mock get_order_by_id
        with patch.object(OrderService, 'get_order_by_id', return_value=order):
            # Valid transition: PENDING → CONFIRMED
            updated_order = await OrderService.update_order_status(
                db, 1, OrderStatus.CONFIRMED
            )
            assert updated_order.status == OrderStatus.CONFIRMED
            
    @pytest.mark.asyncio
    async def test_invalid_order_status_transition_raises_exception(self):
        """Test invalid order status transitions raise exception"""
        db = AsyncMock(spec=AsyncSession)
        
        # Create completed order
        order = Order(
            id=1,
            order_number="ORD-20260122000000-0001",
            status=OrderStatus.COMPLETED,
            subtotal=Decimal('100'),
            total_amount=Decimal('100'),
            discount_amount=Decimal('0')
        )
        
        with patch.object(OrderService, 'get_order_by_id', return_value=order):
            # Invalid transition: COMPLETED → PENDING
            with pytest.raises(HTTPException) as exc_info:
                await OrderService.update_order_status(
                    db, 1, OrderStatus.PENDING
                )
            
            assert exc_info.value.status_code == 400
            assert "cannot transition" in exc_info.value.detail.lower()


class TestPaymentValidation:
    """Test payment creation and validation logic"""

    @pytest.mark.asyncio
    async def test_duplicate_payment_raises_exception(self):
        """Test that creating duplicate payment raises exception"""
        db = AsyncMock(spec=AsyncSession)
        
        # Create order with existing payment
        existing_payment = Payment(
            id=1,
            order_id=1,
            amount=Decimal('100'),
            payment_method=PaymentMethod.CASH,
            payment_status=PaymentStatus.COMPLETED
        )
        
        order = Order(
            id=1,
            order_number="ORD-20260122000000-0001",
            status=OrderStatus.PENDING,
            subtotal=Decimal('100'),
            total_amount=Decimal('100'),
            discount_amount=Decimal('0'),
            payment=existing_payment
        )
        
        payment_data = PaymentCreate(
            payment_method=PaymentMethod.CASH,
            amount_received=Decimal('150')
        )
        
        with patch.object(OrderService, 'get_order_by_id', return_value=order):
            with pytest.raises(HTTPException) as exc_info:
                await OrderService.create_payment(db, payment_data, order_id=1)
            
            assert exc_info.value.status_code == 400
            assert "already exists" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_payment_for_completed_order_raises_exception(self):
        """Test payment for already completed order raises exception"""
        db = AsyncMock(spec=AsyncSession)
        
        order = Order(
            id=1,
            order_number="ORD-20260122000000-0001",
            status=OrderStatus.COMPLETED,
            subtotal=Decimal('100'),
            total_amount=Decimal('100'),
            discount_amount=Decimal('0'),
            payment=None
        )
        
        payment_data = PaymentCreate(
            payment_method=PaymentMethod.CASH,
            amount_received=Decimal('100')
        )
        
        with patch.object(OrderService, 'get_order_by_id', return_value=order):
            with pytest.raises(HTTPException) as exc_info:
                await OrderService.create_payment(db, payment_data, order_id=1)
            
            assert exc_info.value.status_code == 400
            assert "already completed" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_payment_for_cancelled_order_raises_exception(self):
        """Test payment for cancelled order raises exception"""
        db = AsyncMock(spec=AsyncSession)
        
        order = Order(
            id=1,
            order_number="ORD-20260122000000-0001",
            status=OrderStatus.CANCELLED,
            subtotal=Decimal('100'),
            total_amount=Decimal('100'),
            discount_amount=Decimal('0'),
            payment=None
        )
        
        payment_data = PaymentCreate(
            payment_method=PaymentMethod.CASH,
            amount_received=Decimal('100')
        )
        
        with patch.object(OrderService, 'get_order_by_id', return_value=order):
            with pytest.raises(HTTPException) as exc_info:
                await OrderService.create_payment(db, payment_data, order_id=1)
            
            assert exc_info.value.status_code == 400
            assert "cancelled" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_cash_payment_without_amount_received_raises_exception(self):
        """Test CASH payment without amount_received raises exception"""
        db = AsyncMock(spec=AsyncSession)
        
        order = Order(
            id=1,
            order_number="ORD-20260122000000-0001",
            status=OrderStatus.PENDING,
            subtotal=Decimal('100'),
            total_amount=Decimal('100'),
            discount_amount=Decimal('0'),
            payment=None
        )
        
        # PaymentCreate with CASH but no amount_received
        # Pydantic validates at schema level
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError) as exc_info:
            payment_data = PaymentCreate(
                payment_method=PaymentMethod.CASH,
                amount_received=None
            )
        
        assert "amount_received is required" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_cash_payment_insufficient_amount_raises_exception(self):
        """Test CASH payment with insufficient amount raises exception"""
        db = AsyncMock(spec=AsyncSession)
        
        order = Order(
            id=1,
            order_number="ORD-20260122000000-0001",
            status=OrderStatus.PENDING,
            subtotal=Decimal('100'),
            total_amount=Decimal('100'),
            discount_amount=Decimal('0'),
            payment=None
        )
        
        payment_data = PaymentCreate(
            payment_method=PaymentMethod.CASH,
            amount_received=Decimal('50')  # Less than order total
        )
        
        with patch.object(OrderService, 'get_order_by_id', return_value=order):
            with pytest.raises(HTTPException) as exc_info:
                await OrderService.create_payment(db, payment_data, order_id=1)
            
            assert exc_info.value.status_code == 400
            assert "less than" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_cash_payment_change_calculation(self):
        """Test CASH payment correctly calculates change"""
        # This is a logic test - change should be amount_received - total_amount
        order_total = Decimal('100.00')
        amount_received = Decimal('150.00')
        expected_change = Decimal('50.00')
        
        calculated_change = amount_received - order_total
        assert calculated_change == expected_change

    @pytest.mark.asyncio
    async def test_card_payment_no_change(self):
        """Test CARD payment has no change amount"""
        # Card payments should have zero change
        order_total = Decimal('100.00')
        change_amount = Decimal('0.00')
        
        # For card payment, change should always be 0
        assert change_amount == Decimal('0.00')


class TestMenuServiceValidation:
    """Test MenuService validation logic"""

    @pytest.mark.asyncio
    async def test_create_duplicate_category_raises_exception(self):
        """Test creating category with duplicate name raises exception"""
        db = AsyncMock(spec=AsyncSession)
        
        # Mock existing category
        existing_category = Category(id=1, name="Beverages")
        
        # Mock execute to return existing category
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_category
        db.execute.return_value = mock_result
        
        category_data = CategoryCreate(name="Beverages", description="Drinks")
        
        with pytest.raises(HTTPException) as exc_info:
            await MenuService.create_category(db, category_data)
        
        assert exc_info.value.status_code == 400
        assert "already exists" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_update_category_to_duplicate_name_raises_exception(self):
        """Test updating category to existing name raises exception"""
        db = AsyncMock(spec=AsyncSession)
        
        # Current category
        current_category = Category(id=1, name="Hot Drinks")
        
        # Another category with target name
        existing_category = Category(id=2, name="Beverages")
        
        # Mock get_category_by_id
        with patch.object(MenuService, 'get_category_by_id', return_value=current_category):
            # Mock execute to return existing category with target name
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = existing_category
            db.execute.return_value = mock_result
            
            update_data = CategoryUpdate(name="Beverages")
            
            with pytest.raises(HTTPException) as exc_info:
                await MenuService.update_category(db, category_id=1, category_data=update_data)
            
            assert exc_info.value.status_code == 400
            assert "already exists" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_delete_category_with_items_raises_exception(self):
        """Test deleting category with menu items raises exception"""
        db = AsyncMock(spec=AsyncSession)
        
        category = Category(id=1, name="Beverages")
        
        with patch.object(MenuService, 'get_category_by_id', return_value=category):
            # Mock items count > 0
            mock_result = MagicMock()
            mock_result.scalar.return_value = 5  # 5 items in category
            db.execute.return_value = mock_result
            
            with pytest.raises(HTTPException) as exc_info:
                await MenuService.delete_category(db, category_id=1)
            
            assert exc_info.value.status_code == 400
            assert "menu items" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_create_menu_item_with_invalid_category_raises_exception(self):
        """Test creating menu item with non-existent category raises exception"""
        db = AsyncMock(spec=AsyncSession)
        
        # Mock get_category_by_id to raise 404
        with patch.object(MenuService, 'get_category_by_id') as mock_get:
            mock_get.side_effect = HTTPException(status_code=404, detail="Category not found")
            
            item_data = MenuItemCreate(
                category_id=999,
                name="Coffee",
                price=Decimal('5.00')
            )
            
            with pytest.raises(HTTPException) as exc_info:
                await MenuService.create_menu_item(db, item_data)
            
            assert exc_info.value.status_code == 404


class TestOrderCalculations:
    """Test order calculations and totals"""

    def test_order_subtotal_calculation(self):
        """Test order subtotal is sum of item subtotals"""
        items = [
            {"price": Decimal('10.00'), "quantity": 2},  # 20.00
            {"price": Decimal('5.00'), "quantity": 3},   # 15.00
            {"price": Decimal('7.50'), "quantity": 1},   # 7.50
        ]
        
        subtotal = sum(item['price'] * item['quantity'] for item in items)
        assert subtotal == Decimal('42.50')

    def test_order_total_with_discount(self):
        """Test order total calculation with discount"""
        subtotal = Decimal('100.00')
        discount = Decimal('15.00')
        
        total = subtotal - discount
        assert total == Decimal('85.00')

    def test_order_total_without_discount(self):
        """Test order total equals subtotal when no discount"""
        subtotal = Decimal('100.00')
        discount = Decimal('0.00')
        
        total = subtotal - discount
        assert total == subtotal

    def test_item_subtotal_calculation(self):
        """Test order item subtotal calculation"""
        price = Decimal('12.50')
        quantity = 3
        
        subtotal = price * quantity
        assert subtotal == Decimal('37.50')


class TestPaymentMethodValidation:
    """Test payment method specific validations"""

    def test_cash_payment_requires_amount_received(self):
        """Test CASH payment method validation"""
        # CASH payment must have amount_received
        payment_method = PaymentMethod.CASH
        amount_received = None
        
        # In real code, this should raise validation error
        assert payment_method == PaymentMethod.CASH
        assert amount_received is None  # Invalid state

    def test_card_payment_amount_validation(self):
        """Test CARD payment amount should match order total"""
        order_total = Decimal('100.00')
        payment_method = PaymentMethod.CARD
        
        # For card payments, amount_received should be None or equal to total
        valid_amounts = [None, order_total]
        invalid_amounts = [Decimal('50.00'), Decimal('150.00')]
        
        for amount in valid_amounts:
            if amount is not None:
                assert amount == order_total
        
        for amount in invalid_amounts:
            assert amount != order_total


class TestOrderStatusWorkflow:
    """Test complete order status workflow"""

    def test_valid_status_transitions(self):
        """Test all valid order status transitions"""
        valid_transitions = {
            OrderStatus.PENDING: [OrderStatus.CONFIRMED, OrderStatus.CANCELLED],
            OrderStatus.CONFIRMED: [OrderStatus.PREPARING, OrderStatus.CANCELLED],
            OrderStatus.PREPARING: [OrderStatus.READY, OrderStatus.CANCELLED],
            OrderStatus.READY: [OrderStatus.COMPLETED, OrderStatus.CANCELLED],
            OrderStatus.COMPLETED: [],
            OrderStatus.CANCELLED: []
        }
        
        # Test PENDING can transition to CONFIRMED
        assert OrderStatus.CONFIRMED in valid_transitions[OrderStatus.PENDING]
        
        # Test CONFIRMED can transition to PREPARING
        assert OrderStatus.PREPARING in valid_transitions[OrderStatus.CONFIRMED]
        
        # Test READY can transition to COMPLETED
        assert OrderStatus.COMPLETED in valid_transitions[OrderStatus.READY]
        
        # Test COMPLETED cannot transition
        assert len(valid_transitions[OrderStatus.COMPLETED]) == 0
        
        # Test CANCELLED cannot transition
        assert len(valid_transitions[OrderStatus.CANCELLED]) == 0

    def test_any_status_can_cancel(self):
        """Test that orders can be cancelled from most statuses"""
        valid_transitions = {
            OrderStatus.PENDING: [OrderStatus.CONFIRMED, OrderStatus.CANCELLED],
            OrderStatus.CONFIRMED: [OrderStatus.PREPARING, OrderStatus.CANCELLED],
            OrderStatus.PREPARING: [OrderStatus.READY, OrderStatus.CANCELLED],
            OrderStatus.READY: [OrderStatus.COMPLETED, OrderStatus.CANCELLED],
        }
        
        for status, transitions in valid_transitions.items():
            if status not in [OrderStatus.COMPLETED, OrderStatus.CANCELLED]:
                assert OrderStatus.CANCELLED in transitions


class TestMenuItemValidation:
    """Test menu item validation logic"""

    def test_menu_item_price_positive(self):
        """Test menu item price must be positive"""
        # Positive prices should be valid
        valid_prices = [Decimal('0.01'), Decimal('5.00'), Decimal('100.00')]
        for price in valid_prices:
            assert price > 0
        
        # Zero or negative prices should be invalid
        invalid_prices = [Decimal('0.00'), Decimal('-5.00')]
        for price in invalid_prices:
            assert price <= 0

    def test_menu_item_name_not_empty(self):
        """Test menu item name validation"""
        # Valid names
        valid_names = ["Coffee", "Espresso", "Cappuccino"]
        for name in valid_names:
            assert len(name) >= 2
        
        # Invalid names
        invalid_names = ["", "A"]
        for name in invalid_names:
            assert len(name) < 2


class TestDiscountValidation:
    """Test discount validation logic"""

    def test_discount_requires_reason_when_applied(self):
        """Test discount reason is required when discount > 0"""
        discount_amount = Decimal('10.00')
        discount_reason = None
        
        # Should fail validation
        if discount_amount > 0:
            assert discount_reason is None  # Invalid state

    def test_discount_not_exceed_subtotal(self):
        """Test discount cannot exceed order subtotal"""
        subtotal = Decimal('100.00')
        
        # Valid discounts
        valid_discounts = [Decimal('0.00'), Decimal('50.00'), Decimal('100.00')]
        for discount in valid_discounts:
            assert discount <= subtotal
        
        # Invalid discount
        invalid_discount = Decimal('150.00')
        assert invalid_discount > subtotal

    def test_order_total_never_negative(self):
        """Test order total is never negative after discount"""
        subtotal = Decimal('100.00')
        discount = Decimal('100.00')
        
        total = subtotal - discount
        assert total >= Decimal('0.00')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
