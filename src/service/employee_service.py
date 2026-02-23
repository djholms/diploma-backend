"""
Employee service for managing organization employees.
Handles CRUD operations, verification, and import/export.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from fastapi import HTTPException, status
import uuid
import qrcode
import io
import base64
import bcrypt

from src.data.models.employee import Employee
from src.model.employee import (
    EmployeeCreate, EmployeeUpdate, EmployeeResponse, 
    EmployeeVerifyQR, EmployeeVerifyPIN, EmployeeImportItem
)


class EmployeeService:
    """Service for employee management"""

    @staticmethod
    def _hash_pin(pin: str) -> str:
        """Hash PIN code using bcrypt"""
        # Truncate to 72 bytes to comply with bcrypt limit
        pin_bytes = pin.encode('utf-8')[:72]
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(pin_bytes, salt)
        return hashed.decode('utf-8')

    @staticmethod
    def _verify_pin(plain_pin: str, hashed_pin: str) -> bool:
        """Verify PIN code using bcrypt"""
        # Truncate to 72 bytes to comply with bcrypt limit
        pin_bytes = plain_pin.encode('utf-8')[:72]
        return bcrypt.checkpw(pin_bytes, hashed_pin.encode('utf-8'))

    @staticmethod
    def _generate_qr_code(employee_id: int, personnel_number: str) -> str:
        """Generate unique QR code for employee"""
        # Create unique identifier
        unique_id = f"EMP-{employee_id}-{personnel_number}-{uuid.uuid4().hex[:8]}"
        return unique_id

    @staticmethod
    async def create_employee(
        db: AsyncSession,
        employee_data: EmployeeCreate
    ) -> Employee:
        """
        Create new employee.
        Generates QR code and optionally hashes PIN.
        """
        # Check if personnel_number already exists
        result = await db.execute(
            select(Employee).where(Employee.personnel_number == employee_data.personnel_number)
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Employee with personnel number '{employee_data.personnel_number}' already exists"
            )

        # Create employee
        employee = Employee(
            personnel_number=employee_data.personnel_number,
            full_name=employee_data.full_name,
            position=employee_data.position,
            photo_url=employee_data.photo_url,
            notes=employee_data.notes,
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        # Hash PIN if provided
        if employee_data.pin_code:
            employee.pin_code = EmployeeService._hash_pin(employee_data.pin_code)

        db.add(employee)
        await db.flush()  # Get ID before generating QR

        # Generate QR code
        employee.qr_code = EmployeeService._generate_qr_code(
            employee.id, employee.personnel_number
        )

        await db.commit()
        await db.refresh(employee)
        return employee

    @staticmethod
    async def get_employee(db: AsyncSession, employee_id: int) -> Optional[Employee]:
        """Get employee by ID"""
        result = await db.execute(
            select(Employee).where(Employee.id == employee_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_employee_by_personnel_number(
        db: AsyncSession, 
        personnel_number: str
    ) -> Optional[Employee]:
        """Get employee by personnel number"""
        result = await db.execute(
            select(Employee).where(Employee.personnel_number == personnel_number)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_employee_by_qr(db: AsyncSession, qr_code: str) -> Optional[Employee]:
        """Get employee by QR code"""
        result = await db.execute(
            select(Employee).where(Employee.qr_code == qr_code)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_employees(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        search: Optional[str] = None
    ) -> tuple[list[Employee], int]:
        """
        List employees with filtering.
        Returns (employees, total_count).
        """
        query = select(Employee)

        # Apply filters
        filters = []
        if is_active is not None:
            filters.append(Employee.is_active == is_active)
        
        if search:
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Employee.full_name.ilike(search_pattern),
                    Employee.personnel_number.ilike(search_pattern),
                    Employee.position.ilike(search_pattern)
                )
            )

        if filters:
            query = query.where(and_(*filters))

        # Get total count
        count_query = select(func.count()).select_from(Employee)
        if filters:
            count_query = count_query.where(and_(*filters))
        total_result = await db.execute(count_query)
        total = total_result.scalar_one()

        # Get paginated results
        query = query.offset(skip).limit(limit).order_by(Employee.full_name)
        result = await db.execute(query)
        employees = result.scalars().all()

        return list(employees), total

    @staticmethod
    async def update_employee(
        db: AsyncSession,
        employee_id: int,
        employee_data: EmployeeUpdate
    ) -> Employee:
        """Update employee information"""
        employee = await EmployeeService.get_employee(db, employee_id)
        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Employee with ID {employee_id} not found"
            )

        # Update fields
        update_data = employee_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(employee, field, value)

        employee.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(employee)
        return employee

    @staticmethod
    async def deactivate_employee(
        db: AsyncSession,
        employee_id: int,
        reason: Optional[str] = None
    ) -> Employee:
        """Deactivate employee (mark as inactive)"""
        employee = await EmployeeService.get_employee(db, employee_id)
        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Employee with ID {employee_id} not found"
            )

        employee.is_active = False
        employee.deactivated_at = datetime.utcnow()
        employee.updated_at = datetime.utcnow()
        if reason:
            employee.notes = f"{employee.notes or ''}\n[Deactivated: {reason}]".strip()

        await db.commit()
        await db.refresh(employee)
        return employee

    @staticmethod
    async def reactivate_employee(db: AsyncSession, employee_id: int) -> Employee:
        """Reactivate employee"""
        employee = await EmployeeService.get_employee(db, employee_id)
        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Employee with ID {employee_id} not found"
            )

        employee.is_active = True
        employee.deactivated_at = None
        employee.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(employee)
        return employee

    @staticmethod
    async def verify_employee_qr(
        db: AsyncSession,
        qr_code: str
    ) -> tuple[bool, Optional[Employee], Optional[str]]:
        """
        Verify employee by QR code.
        Returns (verified, employee, message).
        """
        employee = await EmployeeService.get_employee_by_qr(db, qr_code)
        
        if not employee:
            return False, None, "QR code not found"
        
        if not employee.is_active:
            return False, employee, "Employee is inactive"
        
        return True, employee, "Verification successful"

    @staticmethod
    async def verify_employee_pin(
        db: AsyncSession,
        personnel_number: str,
        pin_code: str
    ) -> tuple[bool, Optional[Employee], Optional[str]]:
        """
        Verify employee by personnel number and PIN.
        Returns (verified, employee, message).
        """
        employee = await EmployeeService.get_employee_by_personnel_number(
            db, personnel_number
        )
        
        if not employee:
            return False, None, "Employee not found"
        
        if not employee.is_active:
            return False, employee, "Employee is inactive"
        
        if not employee.pin_code:
            return False, employee, "PIN code not set for this employee"
        
        if not EmployeeService._verify_pin(pin_code, employee.pin_code):
            return False, employee, "Invalid PIN code"
        
        return True, employee, "Verification successful"

    @staticmethod
    async def import_employees(
        db: AsyncSession,
        employees_data: list[EmployeeImportItem]
    ) -> tuple[int, int, list[dict]]:
        """
        Import multiple employees.
        Returns (success_count, failed_count, errors).
        """
        success_count = 0
        failed_count = 0
        errors = []

        for idx, emp_data in enumerate(employees_data):
            try:
                # Check if already exists
                existing = await EmployeeService.get_employee_by_personnel_number(
                    db, emp_data.personnel_number
                )
                if existing:
                    errors.append({
                        "row": idx + 1,
                        "personnel_number": emp_data.personnel_number,
                        "error": "Already exists"
                    })
                    failed_count += 1
                    continue

                # Create employee
                employee = Employee(
                    personnel_number=emp_data.personnel_number,
                    full_name=emp_data.full_name,
                    position=emp_data.position,
                    notes=emp_data.notes,
                    is_active=True,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                db.add(employee)
                await db.flush()

                # Generate QR
                employee.qr_code = EmployeeService._generate_qr_code(
                    employee.id, employee.personnel_number
                )
                success_count += 1

            except Exception as e:
                errors.append({
                    "row": idx + 1,
                    "personnel_number": emp_data.personnel_number,
                    "error": str(e)
                })
                failed_count += 1

        await db.commit()
        return success_count, failed_count, errors

    @staticmethod
    async def delete_employee(db: AsyncSession, employee_id: int) -> None:
        """Delete employee (hard delete)"""
        employee = await EmployeeService.get_employee(db, employee_id)
        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Employee with ID {employee_id} not found"
            )

        await db.delete(employee)
        await db.commit()
