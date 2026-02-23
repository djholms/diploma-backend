"""Common response schemas"""
from typing import Optional, Generic, TypeVar
from pydantic import BaseModel


T = TypeVar('T')


class ResponseModel(BaseModel, Generic[T]):
    """Generic response model"""
    success: bool = True
    message: Optional[str] = None
    data: Optional[T] = None


class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    message: str
    detail: Optional[str] = None
