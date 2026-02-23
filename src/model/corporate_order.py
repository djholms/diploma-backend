"""
Pydantic models for Corporate Order API.
"""
from datetime import datetime, date
from typing import Optional
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator
from enum import Enum


# Enums
class CorporateOrderStatus(str, Enum):
    """Corporate order status"""
    DRAFT = "DRAFT"
    CONFIRMED = "CONFIRMED"
    PREPARING = "PREPARING"
    READY = "READY"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


# Base schemas
class CorporateOrderItemBase(BaseModel):
    """Base schema for order item"""
    menu_item_id: int = Field(..., gt=0, description="ID страви з меню")
    quantity: int = Field(..., gt=0, description="Кількість порцій")


class CorporateOrderBase(BaseModel):
    """Base schema for corporate order"""
    order_date: date = Field(..., description="Дата, на яку замовлено")
    organization_name: str = Field(..., min_length=1, max_length=200,
                                   description="Назва організації")
    contact_person: Optional[str] = Field(None, max_length=200,
                                         description="Контактна особа")
    contact_phone: Optional[str] = Field(None, max_length=20,
                                        description="Контактний телефон")
    notes: Optional[str] = Field(None, description="Додаткові примітки")


# Request schemas
class CorporateOrderCreate(CorporateOrderBase):
    """Schema for creating corporate order"""
    items: list[CorporateOrderItemBase] = Field(..., min_length=1,
                                                description="Список страв")


class CorporateOrderUpdate(BaseModel):
    """Schema for updating corporate order"""
    order_date: Optional[date] = None
    organization_name: Optional[str] = Field(None, min_length=1, max_length=200)
    contact_person: Optional[str] = Field(None, max_length=200)
    contact_phone: Optional[str] = Field(None, max_length=20)
    notes: Optional[str] = None
    items: Optional[list[CorporateOrderItemBase]] = None


class CorporateOrderConfirm(BaseModel):
    """Schema for confirming order"""
    pass


class CorporateOrderStatusUpdate(BaseModel):
    """Schema for updating order status"""
    status: CorporateOrderStatus = Field(..., description="Новий статус")


# Response schemas
class CorporateOrderItemResponse(BaseModel):
    """Schema for order item response"""
    id: int
    menu_item_id: int
    item_name: str
    item_price: Decimal
    quantity: int
    subtotal: Decimal
    created_at: datetime

    class Config:
        from_attributes = True


class CorporateOrderResponse(CorporateOrderBase):
    """Schema for corporate order response"""
    id: int
    order_number: str
    status: CorporateOrderStatus
    total_portions: int
    total_amount: Decimal
    created_by_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    confirmed_at: Optional[datetime]
    completed_at: Optional[datetime]
    items: list[CorporateOrderItemResponse] = []

    class Config:
        from_attributes = True


class CorporateOrderListResponse(BaseModel):
    """Schema for list of corporate orders"""
    orders: list[CorporateOrderResponse]
    total: int
    page: int
    page_size: int


# Meal distribution schemas
class MealDistributionBase(BaseModel):
    """Base schema for meal distribution"""
    employee_id: int = Field(..., gt=0, description="ID працівника")
    verification_method: Optional[str] = Field(None, max_length=20,
                                              description="Метод верифікації: QR, PIN, MANUAL")
    notes: Optional[str] = None


class MealDistributionCreate(MealDistributionBase):
    """Schema for creating meal distribution"""
    pass


class MealDistributionCancel(BaseModel):
    """Schema for cancelling meal distribution"""
    cancellation_reason: str = Field(..., min_length=1, max_length=500,
                                    description="Причина скасування")


class MealDistributionResponse(BaseModel):
    """Schema for meal distribution response"""
    id: int
    corporate_order_id: int
    employee_id: int
    distributed_at: datetime
    distributed_by_id: Optional[int]
    verification_method: Optional[str]
    is_cancelled: bool
    cancelled_at: Optional[datetime]
    cancelled_by_id: Optional[int]
    cancellation_reason: Optional[str]
    notes: Optional[str]

    class Config:
        from_attributes = True


class MealDistributionListResponse(BaseModel):
    """Schema for list of meal distributions"""
    distributions: list[MealDistributionResponse]
    total: int


# Statistics schemas
class CorporateOrderStatistics(BaseModel):
    """Statistics for corporate orders"""
    total_orders: int
    total_portions: int
    total_amount: Decimal
    orders_by_status: dict[str, int]
    distributed_meals: int
    pending_distributions: int


# Weekly order schemas
class WeeklyOrderCreate(BaseModel):
    """Schema for creating weekly orders"""
    start_date: date = Field(..., description="Дата початку тижня")
    organization_name: str = Field(..., min_length=1, max_length=200)
    contact_person: Optional[str] = Field(None, max_length=200)
    contact_phone: Optional[str] = Field(None, max_length=20)
    items: list[CorporateOrderItemBase] = Field(..., min_length=1,
                                                description="Список страв (однаковий для всіх днів)")
    notes: Optional[str] = None

    @field_validator('start_date')
    def validate_start_date(cls, v):
        """Validate that start_date is Monday"""
        if v.weekday() != 0:
            raise ValueError('start_date must be Monday')
        return v


class WeeklyOrderResponse(BaseModel):
    """Response for weekly order creation"""
    created_orders: list[CorporateOrderResponse]
    success_count: int
