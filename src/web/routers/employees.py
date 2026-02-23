"""
API router for employee management.
Handles CRUD operations, verification, and import/export.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from src.data.database import get_async_session
from src.web.dependencies import get_current_user, require_role
from src.data.models.user import User
from src.service.employee_service import EmployeeService
from src.model.employee import (
    EmployeeCreate, EmployeeUpdate, EmployeeResponse, EmployeeListResponse,
    EmployeeDeactivate, EmployeeVerifyQR, EmployeeVerifyPIN, EmployeeVerifyResponse,
    EmployeeImportRequest, EmployeeImportResponse
)

router = APIRouter(prefix="/employees", tags=["employees"])


@router.post("/", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    employee_data: EmployeeCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Create new employee.
    Requires admin or manager role.
    """
    employee = await EmployeeService.create_employee(db, employee_data)
    return employee


@router.get("/", response_model=EmployeeListResponse)
async def list_employees(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of records"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    search: Optional[str] = Query(None, description="Search by name, personnel number, or position"),
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """
    List all employees with filtering.
    """
    employees, total = await EmployeeService.list_employees(
        db, skip=skip, limit=limit, is_active=is_active, search=search
    )
    
    page = skip // limit + 1 if limit > 0 else 1
    
    return {
        "employees": employees,
        "total": total,
        "page": page,
        "page_size": limit
    }


@router.get("/{employee_id}", response_model=EmployeeResponse)
async def get_employee(
    employee_id: int,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Get employee by ID"""
    employee = await EmployeeService.get_employee(db, employee_id)
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID {employee_id} not found"
        )
    return employee


@router.put("/{employee_id}", response_model=EmployeeResponse)
async def update_employee(
    employee_id: int,
    employee_data: EmployeeUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Update employee information.
    Requires admin or manager role.
    """
    employee = await EmployeeService.update_employee(db, employee_id, employee_data)
    return employee


@router.post("/{employee_id}/deactivate", response_model=EmployeeResponse)
async def deactivate_employee(
    employee_id: int,
    deactivate_data: EmployeeDeactivate,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Deactivate employee (mark as inactive).
    Requires admin or manager role.
    """
    employee = await EmployeeService.deactivate_employee(
        db, employee_id, deactivate_data.reason
    )
    return employee


@router.post("/{employee_id}/reactivate", response_model=EmployeeResponse)
async def reactivate_employee(
    employee_id: int,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Reactivate employee.
    Requires admin or manager role.
    """
    employee = await EmployeeService.reactivate_employee(db, employee_id)
    return employee


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_employee(
    employee_id: int,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin"]))
):
    """
    Delete employee (hard delete).
    Requires admin role.
    """
    await EmployeeService.delete_employee(db, employee_id)
    return None


# Verification endpoints

@router.post("/verify/qr", response_model=EmployeeVerifyResponse)
async def verify_employee_qr(
    verify_data: EmployeeVerifyQR,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """
    Verify employee by QR code.
    Used for meal distribution.
    """
    verified, employee, message = await EmployeeService.verify_employee_qr(
        db, verify_data.qr_code
    )
    
    return {
        "verified": verified,
        "employee": employee,
        "message": message
    }


@router.post("/verify/pin", response_model=EmployeeVerifyResponse)
async def verify_employee_pin(
    verify_data: EmployeeVerifyPIN,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """
    Verify employee by personnel number and PIN code.
    Used for meal distribution.
    """
    verified, employee, message = await EmployeeService.verify_employee_pin(
        db, verify_data.personnel_number, verify_data.pin_code
    )
    
    return {
        "verified": verified,
        "employee": employee,
        "message": message
    }


# Import/Export endpoints

@router.post("/import", response_model=EmployeeImportResponse)
async def import_employees(
    import_data: EmployeeImportRequest,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Import multiple employees from JSON.
    Requires admin or manager role.
    """
    success_count, failed_count, errors = await EmployeeService.import_employees(
        db, import_data.employees
    )
    
    return {
        "success_count": success_count,
        "failed_count": failed_count,
        "errors": errors
    }


@router.get("/export/csv")
async def export_employees_csv(
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["admin", "manager"]))
):
    """
    Export employees to CSV format.
    Requires admin or manager role.
    """
    from fastapi.responses import StreamingResponse
    import csv
    from io import StringIO
    
    employees, _ = await EmployeeService.list_employees(
        db, skip=0, limit=10000, is_active=is_active
    )
    
    # Create CSV
    output = StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        "ID", "Personnel Number", "Full Name", "Position", 
        "Is Active", "Created At", "QR Code"
    ])
    
    # Write data
    for emp in employees:
        writer.writerow([
            emp.id,
            emp.personnel_number,
            emp.full_name,
            emp.position or "",
            "Yes" if emp.is_active else "No",
            emp.created_at.isoformat(),
            emp.qr_code or ""
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=employees.csv"}
    )
