"""
Pydantic models for Employee API.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


# Base schemas
class EmployeeBase(BaseModel):
    """Base employee schema"""
    personnel_number: str = Field(..., min_length=1, max_length=50, 
                                  description="Табельний номер працівника")
    full_name: str = Field(..., min_length=1, max_length=200,
                          description="ПІБ працівника")
    position: Optional[str] = Field(None, max_length=200,
                                   description="Посада працівника")
    photo_url: Optional[str] = Field(None, max_length=500,
                                    description="URL фото працівника")
    notes: Optional[str] = Field(None, description="Додаткові примітки")


# Request schemas
class EmployeeCreate(EmployeeBase):
    """Schema for creating employee"""
    pin_code: Optional[str] = Field(None, min_length=4, max_length=20,
                                   description="PIN-код для верифікації (опціонально)")


class EmployeeUpdate(BaseModel):
    """Schema for updating employee"""
    personnel_number: Optional[str] = Field(None, min_length=1, max_length=50)
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    position: Optional[str] = Field(None, max_length=200)
    photo_url: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class EmployeeDeactivate(BaseModel):
    """Schema for deactivating employee"""
    reason: Optional[str] = Field(None, description="Причина деактивації")


# Response schemas
class EmployeeResponse(EmployeeBase):
    """Schema for employee response"""
    id: int
    qr_code: Optional[str] = Field(None, description="QR-код для верифікації")
    is_active: bool
    created_at: datetime
    updated_at: datetime
    deactivated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class EmployeeListResponse(BaseModel):
    """Schema for list of employees"""
    employees: list[EmployeeResponse]
    total: int
    page: int
    page_size: int


# Verification schemas
class EmployeeVerifyQR(BaseModel):
    """Schema for QR code verification"""
    qr_code: str = Field(..., description="QR-код працівника")


class EmployeeVerifyPIN(BaseModel):
    """Schema for PIN code verification"""
    personnel_number: str = Field(..., description="Табельний номер")
    pin_code: str = Field(..., description="PIN-код")


class EmployeeVerifyResponse(BaseModel):
    """Response for employee verification"""
    verified: bool
    employee: Optional[EmployeeResponse] = None
    message: Optional[str] = None


# Import/Export schemas
class EmployeeImportItem(BaseModel):
    """Schema for single employee import"""
    personnel_number: str
    full_name: str
    position: Optional[str] = None
    notes: Optional[str] = None


class EmployeeImportRequest(BaseModel):
    """Schema for bulk employee import"""
    employees: list[EmployeeImportItem] = Field(..., min_length=1)


class EmployeeImportResponse(BaseModel):
    """Response for employee import"""
    success_count: int
    failed_count: int
    errors: list[dict] = []
