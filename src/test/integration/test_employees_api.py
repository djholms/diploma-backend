"""
Integration tests for Employees API.
Tests employee CRUD operations, verification, and import/export.
"""
import pytest
from httpx import AsyncClient
from datetime import datetime


class TestEmployeeCreationAPI:
    """Tests for employee creation"""

    @pytest.mark.asyncio
    async def test_create_employee(self, client: AsyncClient, admin_token: str):
        """Test creating a new employee"""
        response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "EMP001",
                "full_name": "Іван Петренко",
                "position": "Інженер",
                "pin_code": "1234"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["personnel_number"] == "EMP001"
        assert data["full_name"] == "Іван Петренко"
        assert data["position"] == "Інженер"
        assert data["is_active"] is True
        assert "qr_code" in data
        assert "id" in data
        assert "created_at" in data

    @pytest.mark.asyncio
    async def test_create_employee_without_pin(self, client: AsyncClient, admin_token: str):
        """Test creating employee without PIN code"""
        response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "EMP002",
                "full_name": "Марія Коваленко",
                "position": "Бухгалтер"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["personnel_number"] == "EMP002"
        assert "qr_code" in data

    @pytest.mark.asyncio
    async def test_create_employee_duplicate_personnel_number(
        self, client: AsyncClient, admin_token: str
    ):
        """Test that duplicate personnel numbers are rejected"""
        employee_data = {
            "personnel_number": "EMP003",
            "full_name": "Олег Сидоренко",
            "position": "Менеджер"
        }
        
        # Create first employee
        response1 = await client.post(
            "/api/employees/",
            json=employee_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response1.status_code == 201
        
        # Try to create duplicate
        response2 = await client.post(
            "/api/employees/",
            json=employee_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response2.status_code == 400


class TestEmployeeListAPI:
    """Tests for listing employees"""

    @pytest.mark.asyncio
    async def test_list_employees(self, client: AsyncClient, admin_token: str):
        """Test listing all employees"""
        # Create test employees
        for i in range(3):
            await client.post(
                "/api/employees/",
                json={
                    "personnel_number": f"LIST{i+1:03d}",
                    "full_name": f"Працівник {i+1}",
                    "position": f"Посада {i+1}"
                },
                headers={"Authorization": f"Bearer {admin_token}"}
            )
        
        response = await client.get(
            "/api/employees/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "employees" in data
        assert "total" in data
        assert data["total"] >= 3
        assert len(data["employees"]) >= 3

    @pytest.mark.asyncio
    async def test_filter_active_employees(self, client: AsyncClient, admin_token: str):
        """Test filtering employees by active status"""
        # Create active and inactive employees
        emp1 = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "ACT001",
                "full_name": "Активний працівник",
                "position": "Тестова"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        emp1_id = emp1.json()["id"]
        
        emp2 = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "ACT002",
                "full_name": "Неактивний працівник",
                "position": "Тестова"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        emp2_id = emp2.json()["id"]
        
        # Deactivate second employee
        await client.post(
            f"/api/employees/{emp2_id}/deactivate",
            json={"reason": "Звільнення"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        # Filter only active
        response = await client.get(
            "/api/employees/?is_active=true",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        active_ids = [emp["id"] for emp in data["employees"]]
        assert emp1_id in active_ids
        assert emp2_id not in active_ids

    @pytest.mark.asyncio
    async def test_search_employees(self, client: AsyncClient, admin_token: str):
        """Test searching employees by name, number, or position"""
        await client.post(
            "/api/employees/",
            json={
                "personnel_number": "SEARCH001",
                "full_name": "Унікальне Прізвище",
                "position": "Спеціаліст"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        response = await client.get(
            "/api/employees/?search=Унікальне",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert any("Унікальне" in emp["full_name"] for emp in data["employees"])


class TestEmployeeRetrievalAPI:
    """Tests for retrieving individual employees"""

    @pytest.mark.asyncio
    async def test_get_employee_by_id(self, client: AsyncClient, admin_token: str):
        """Test retrieving employee by ID"""
        create_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "GET001",
                "full_name": "Тестовий Працівник",
                "position": "Тестер"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        employee_id = create_response.json()["id"]
        
        response = await client.get(
            f"/api/employees/{employee_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == employee_id
        assert data["personnel_number"] == "GET001"
        assert data["full_name"] == "Тестовий Працівник"

    @pytest.mark.asyncio
    async def test_get_nonexistent_employee(self, client: AsyncClient, admin_token: str):
        """Test retrieving non-existent employee"""
        response = await client.get(
            "/api/employees/999999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 404


class TestEmployeeUpdateAPI:
    """Tests for updating employees"""

    @pytest.mark.asyncio
    async def test_update_employee(self, client: AsyncClient, admin_token: str):
        """Test updating employee information"""
        create_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "UPD001",
                "full_name": "Старе Ім'я",
                "position": "Стара посада"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        employee_id = create_response.json()["id"]
        
        response = await client.put(
            f"/api/employees/{employee_id}",
            json={
                "full_name": "Нове Ім'я",
                "position": "Нова посада"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "Нове Ім'я"
        assert data["position"] == "Нова посада"
        assert data["personnel_number"] == "UPD001"  # Unchanged

    @pytest.mark.asyncio
    async def test_deactivate_employee(self, client: AsyncClient, admin_token: str):
        """Test deactivating employee"""
        create_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "DEACT001",
                "full_name": "Працівник для деактивації",
                "position": "Тестова"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        employee_id = create_response.json()["id"]
        
        response = await client.post(
            f"/api/employees/{employee_id}/deactivate",
            json={"reason": "Звільнення за власним бажанням"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_active"] is False
        assert data["deactivated_at"] is not None

    @pytest.mark.asyncio
    async def test_reactivate_employee(self, client: AsyncClient, admin_token: str):
        """Test reactivating deactivated employee"""
        create_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "REACT001",
                "full_name": "Працівник для реактивації",
                "position": "Тестова"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        employee_id = create_response.json()["id"]
        
        # Deactivate
        await client.post(
            f"/api/employees/{employee_id}/deactivate",
            json={"reason": "Тест"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        # Reactivate
        response = await client.post(
            f"/api/employees/{employee_id}/reactivate",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_active"] is True
        assert data["deactivated_at"] is None


class TestEmployeeVerificationAPI:
    """Tests for employee verification"""

    @pytest.mark.asyncio
    async def test_verify_by_qr_code(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test employee verification by QR code"""
        create_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "VER001",
                "full_name": "Працівник з QR",
                "position": "Тестова"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        qr_code = create_response.json()["qr_code"]
        
        response = await client.post(
            "/api/employees/verify/qr",
            json={"qr_code": qr_code},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["verified"] is True
        assert data["employee"] is not None
        assert data["employee"]["personnel_number"] == "VER001"

    @pytest.mark.asyncio
    async def test_verify_by_pin_code(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test employee verification by PIN code"""
        await client.post(
            "/api/employees/",
            json={
                "personnel_number": "VER002",
                "full_name": "Працівник з PIN",
                "position": "Тестова",
                "pin_code": "5678"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        response = await client.post(
            "/api/employees/verify/pin",
            json={
                "personnel_number": "VER002",
                "pin_code": "5678"
            },
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["verified"] is True
        assert data["employee"]["personnel_number"] == "VER002"

    @pytest.mark.asyncio
    async def test_verify_with_wrong_pin(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test verification fails with wrong PIN"""
        await client.post(
            "/api/employees/",
            json={
                "personnel_number": "VER003",
                "full_name": "Працівник з PIN",
                "position": "Тестова",
                "pin_code": "1111"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        response = await client.post(
            "/api/employees/verify/pin",
            json={
                "personnel_number": "VER003",
                "pin_code": "9999"
            },
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["verified"] is False

    @pytest.mark.asyncio
    async def test_verify_inactive_employee(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test that inactive employees cannot be verified"""
        create_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "VER004",
                "full_name": "Неактивний працівник",
                "position": "Тестова"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        employee_id = create_response.json()["id"]
        qr_code = create_response.json()["qr_code"]
        
        # Deactivate
        await client.post(
            f"/api/employees/{employee_id}/deactivate",
            json={"reason": "Тест"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        # Try to verify
        response = await client.post(
            "/api/employees/verify/qr",
            json={"qr_code": qr_code},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["verified"] is False


class TestEmployeeImportAPI:
    """Tests for bulk employee import"""

    @pytest.mark.asyncio
    async def test_import_employees(self, client: AsyncClient, admin_token: str):
        """Test importing multiple employees"""
        response = await client.post(
            "/api/employees/import",
            json={
                "employees": [
                    {
                        "personnel_number": "IMP001",
                        "full_name": "Імпортований працівник 1",
                        "position": "Посада 1"
                    },
                    {
                        "personnel_number": "IMP002",
                        "full_name": "Імпортований працівник 2",
                        "position": "Посада 2"
                    },
                    {
                        "personnel_number": "IMP003",
                        "full_name": "Імпортований працівник 3",
                        "position": "Посада 3"
                    }
                ]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success_count"] == 3
        assert data["failed_count"] == 0
        assert len(data["errors"]) == 0
