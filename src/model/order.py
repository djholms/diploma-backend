"""Pydantic schemas for orders and payments"""
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, List
from src.data.models.order import OrderStatus, PaymentMethod, PaymentStatus


# OrderItem Schemas
class OrderItemCreate(BaseModel):
    """Schema for creating an order item"""
    menu_item_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0, le=100)
    notes: Optional[str] = Field(None, max_length=500)


class OrderItemResponse(BaseModel):
    """Schema for order item response"""
    id: int
    menu_item_id: int
    item_name: str
    item_price: Decimal
    quantity: int
    subtotal: Decimal
    notes: Optional[str] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Order Schemas
class OrderCreate(BaseModel):
    """Schema for creating an order"""
    items: List[OrderItemCreate] = Field(..., min_length=1)
    discount_amount: Decimal = Field(default=Decimal("0"), ge=0)
    discount_reason: Optional[str] = Field(None, max_length=255)
    notes: Optional[str] = None
    
    @field_validator('discount_reason')
    @classmethod
    def validate_discount_reason(cls, v, info):
        """Discount reason is required if discount_amount > 0"""
        discount_amount = info.data.get('discount_amount', Decimal("0"))
        if discount_amount > 0 and not v:
            raise ValueError('discount_reason is required when discount_amount > 0')
        return v


class OrderUpdate(BaseModel):
    """Schema for updating an order"""
    status: Optional[OrderStatus] = None
    discount_amount: Optional[Decimal] = Field(None, ge=0)
    discount_reason: Optional[str] = Field(None, max_length=255)
    notes: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    """Schema for updating order status"""
    status: OrderStatus


class OrderResponse(BaseModel):
    """Schema for order response"""
    id: int
    order_number: str
    cashier_id: Optional[int] = None
    status: OrderStatus
    subtotal: Decimal
    discount_amount: Decimal
    discount_reason: Optional[str] = None
    total_amount: Decimal
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    items: List[OrderItemResponse] = []
    
    model_config = ConfigDict(from_attributes=True)


class OrderDetailResponse(OrderResponse):
    """Detailed order response with cashier and payment info"""
    cashier_name: Optional[str] = None
    payment_status: Optional[PaymentStatus] = None
    payment_method: Optional[PaymentMethod] = None
    
    model_config = ConfigDict(from_attributes=True)


# Payment Schemas
class PaymentCreate(BaseModel):
    """Schema for creating a payment"""
    payment_method: PaymentMethod
    amount_received: Optional[Decimal] = Field(None, gt=0)
    
    @field_validator('amount_received')
    @classmethod
    def validate_cash_payment(cls, v, info):
        """amount_received is required for cash payments"""
        payment_method = info.data.get('payment_method')
        if payment_method == PaymentMethod.CASH and not v:
            raise ValueError('amount_received is required for cash payments')
        return v


class PaymentUpdate(BaseModel):
    """Schema for updating a payment"""
    payment_status: Optional[PaymentStatus] = None


class PaymentResponse(BaseModel):
    """Schema for payment response"""
    id: int
    order_id: int
    payment_method: PaymentMethod
    payment_status: PaymentStatus
    amount: Decimal
    amount_received: Optional[Decimal] = None
    change_amount: Decimal
    receipt_number: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)


# Receipt Schema
class ReceiptResponse(BaseModel):
    """Schema for receipt"""
    receipt_number: str
    order_number: str
    establishment_name: str
    date: datetime
    cashier_name: str
    items: List[OrderItemResponse]
    subtotal: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    payment_method: PaymentMethod
    amount_received: Optional[Decimal] = None
    change_amount: Decimal
    
    model_config = ConfigDict(from_attributes=True)
