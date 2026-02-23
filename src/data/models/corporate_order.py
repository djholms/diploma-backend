"""
Database models for corporate meal orders.
Manages pre-orders for organization employees.
"""
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import Column, Integer, String, Date, DateTime, Numeric, Text, ForeignKey, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from src.data.database import Base
import enum


class CorporateOrderStatus(str, enum.Enum):
    """Corporate order status enum"""
    DRAFT = "DRAFT"  # Чернетка
    CONFIRMED = "CONFIRMED"  # Підтверджено
    PREPARING = "PREPARING"  # Готується
    READY = "READY"  # Готово до видачі
    COMPLETED = "COMPLETED"  # Завершено
    CANCELLED = "CANCELLED"  # Скасовано


class CorporateOrder(Base):
    """
    Corporate order model for pre-ordering meals for organization.
    Manages meal orders for specific dates.
    """
    __tablename__ = "corporate_orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(50), unique=True, nullable=False, index=True,
                         comment="Номер корпоративного замовлення")
    
    # Order details
    order_date = Column(Date, nullable=False, index=True,
                       comment="Дата, на яку замовлено")
    organization_name = Column(String(200), nullable=False,
                              comment="Назва організації")
    contact_person = Column(String(200), nullable=True,
                           comment="Контактна особа")
    contact_phone = Column(String(20), nullable=True,
                          comment="Контактний телефон")
    
    # Status
    status = Column(SQLEnum(CorporateOrderStatus), 
                   default=CorporateOrderStatus.DRAFT,
                   nullable=False, index=True)
    
    # Pricing
    total_portions = Column(Integer, default=0, nullable=False,
                           comment="Загальна кількість порцій")
    total_amount = Column(Numeric(10, 2), default=Decimal("0.00"), nullable=False,
                         comment="Загальна сума")
    
    # Additional info
    notes = Column(Text, nullable=True,
                  comment="Додаткові примітки")
    
    # User who created
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    confirmed_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    created_by = relationship("User", foreign_keys=[created_by_id])
    items = relationship("CorporateOrderItem", back_populates="order", 
                        cascade="all, delete-orphan")
    distributions = relationship("MealDistribution", back_populates="corporate_order",
                                cascade="all, delete-orphan")

    def __repr__(self):
        return f"<CorporateOrder(id={self.id}, order_number='{self.order_number}', order_date='{self.order_date}')>"


class CorporateOrderItem(Base):
    """
    Items in corporate order.
    Links menu items to corporate orders with quantities.
    """
    __tablename__ = "corporate_order_items"

    id = Column(Integer, primary_key=True, index=True)
    corporate_order_id = Column(Integer, ForeignKey("corporate_orders.id", ondelete="CASCADE"), 
                               nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id", ondelete="RESTRICT"), 
                         nullable=False)
    
    # Item snapshot (for history)
    item_name = Column(String(200), nullable=False,
                      comment="Назва страви на момент замовлення")
    item_price = Column(Numeric(10, 2), nullable=False,
                       comment="Ціна на момент замовлення")
    
    # Quantity
    quantity = Column(Integer, nullable=False, default=1,
                     comment="Кількість порцій")
    subtotal = Column(Numeric(10, 2), nullable=False,
                     comment="Підсумок = ціна × кількість")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    order = relationship("CorporateOrder", back_populates="items")
    menu_item = relationship("MenuItem")

    def __repr__(self):
        return f"<CorporateOrderItem(id={self.id}, order_id={self.corporate_order_id}, item='{self.item_name}', qty={self.quantity})>"


class MealDistribution(Base):
    """
    Meal distribution log.
    Tracks which employees received their meals and when.
    """
    __tablename__ = "meal_distributions"

    id = Column(Integer, primary_key=True, index=True)
    corporate_order_id = Column(Integer, ForeignKey("corporate_orders.id", ondelete="CASCADE"), 
                               nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), 
                        nullable=False, index=True)
    
    # Distribution details
    distributed_at = Column(DateTime, default=datetime.utcnow, nullable=False,
                           comment="Час видачі")
    distributed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), 
                              nullable=True,
                              comment="Хто видав (касир)")
    
    # Verification method
    verification_method = Column(String(20), nullable=True,
                                comment="Метод верифікації: QR, PIN, MANUAL")
    
    # Cancellation
    is_cancelled = Column(Boolean, default=False, nullable=False)
    cancelled_at = Column(DateTime, nullable=True)
    cancelled_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), 
                            nullable=True)
    cancellation_reason = Column(String(500), nullable=True,
                                comment="Причина скасування")
    
    # Additional info
    notes = Column(Text, nullable=True)
    
    # Relationships
    corporate_order = relationship("CorporateOrder", back_populates="distributions")
    employee = relationship("Employee", back_populates="meal_distributions")
    distributed_by = relationship("User", foreign_keys=[distributed_by_id])
    cancelled_by = relationship("User", foreign_keys=[cancelled_by_id])

    def __repr__(self):
        return f"<MealDistribution(id={self.id}, order_id={self.corporate_order_id}, employee_id={self.employee_id})>"
