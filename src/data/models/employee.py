"""
Database models for employee management.
Stores employee information for corporate meal tracking.
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.orm import relationship
from src.data.database import Base


class Employee(Base):
    """
    Employee model for corporate meal management.
    Stores information about organization employees for meal distribution tracking.
    """
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    personnel_number = Column(String(50), unique=True, nullable=False, index=True, 
                             comment="Табельний номер працівника")
    full_name = Column(String(200), nullable=False, index=True,
                      comment="ПІБ працівника")
    position = Column(String(200), nullable=True,
                     comment="Посада працівника")
    photo_url = Column(String(500), nullable=True,
                      comment="URL фото працівника")
    
    # Verification
    qr_code = Column(String(200), unique=True, nullable=True, index=True,
                    comment="QR-код для верифікації")
    pin_code = Column(String(100), nullable=True,
                     comment="PIN-код для верифікації (хешований)")
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False,
                      comment="Чи активний працівник")
    
    # Additional info
    notes = Column(Text, nullable=True,
                  comment="Додаткові примітки")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    deactivated_at = Column(DateTime, nullable=True,
                           comment="Дата деактивації (звільнення)")
    
    # Relationships
    meal_distributions = relationship("MealDistribution", back_populates="employee", 
                                     cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Employee(id={self.id}, personnel_number='{self.personnel_number}', full_name='{self.full_name}')>"
