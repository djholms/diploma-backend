"""
E2E tests for Corporate Meal Management workflows.
Tests complete employee and corporate order workflows.
"""
import pytest
from httpx import AsyncClient
from datetime import date, timedelta


class TestEmployeeManagementWorkflow:
    """Tests for complete employee management workflow"""

    @pytest.mark.asyncio
    async def test_employee_lifecycle(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test complete employee lifecycle: create -> verify -> deactivate -> reactivate"""
        # 1. Create employee
        create_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "WF001",
                "full_name": "Тестовий працівник",
                "position": "Інженер",
                "pin_code": "1234"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert create_response.status_code == 201
        employee_data = create_response.json()
        employee_id = employee_data["id"]
        qr_code = employee_data["qr_code"]
        
        # 2. Verify by QR code
        verify_qr_response = await client.post(
            "/api/employees/verify/qr",
            json={"qr_code": qr_code},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert verify_qr_response.status_code == 200
        assert verify_qr_response.json()["verified"] is True
        
        # 3. Verify by PIN
        verify_pin_response = await client.post(
            "/api/employees/verify/pin",
            json={
                "personnel_number": "WF001",
                "pin_code": "1234"
            },
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert verify_pin_response.status_code == 200
        assert verify_pin_response.json()["verified"] is True
        
        # 4. Update employee
        update_response = await client.put(
            f"/api/employees/{employee_id}",
            json={
                "position": "Старший інженер",
                "notes": "Підвищення"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert update_response.status_code == 200
        assert update_response.json()["position"] == "Старший інженер"
        
        # 5. Deactivate employee
        deactivate_response = await client.post(
            f"/api/employees/{employee_id}/deactivate",
            json={"reason": "Тимчасове звільнення"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert deactivate_response.status_code == 200
        assert deactivate_response.json()["is_active"] is False
        
        # 6. Try to verify inactive employee (should fail)
        verify_inactive_response = await client.post(
            "/api/employees/verify/qr",
            json={"qr_code": qr_code},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert verify_inactive_response.status_code == 200
        assert verify_inactive_response.json()["verified"] is False
        
        # 7. Reactivate employee
        reactivate_response = await client.post(
            f"/api/employees/{employee_id}/reactivate",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert reactivate_response.status_code == 200
        assert reactivate_response.json()["is_active"] is True
        
        # 8. Verify reactivated employee
        verify_again_response = await client.post(
            "/api/employees/verify/qr",
            json={"qr_code": qr_code},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert verify_again_response.status_code == 200
        assert verify_again_response.json()["verified"] is True


class TestCorporateOrderWorkflow:
    """Tests for complete corporate order workflow"""

    @pytest.mark.asyncio
    async def test_order_complete_workflow(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test complete order workflow: create -> confirm -> prepare -> ready -> distribute -> complete"""
        # Setup: Create menu items
        category_response = await client.post(
            "/api/menu/categories",
            json={
                "name": "Обіди",
                "description": "Комплексні обіди",
                "display_order": 1
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        category_id = category_response.json()["id"]
        
        item1_response = await client.post(
            "/api/menu/items",
            json={
                "name": "Комплексний обід №1",
                "description": "Борщ, котлета, компот",
                "price": 75.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item1_id = item1_response.json()["id"]
        
        # 1. Create order (DRAFT)
        order_date = (date.today() + timedelta(days=1)).isoformat()
        create_response = await client.post(
            "/api/corporate-orders/",
            json={
                "order_date": order_date,
                "organization_name": "ТОВ Тестова компанія",
                "contact_person": "Іван Менеджер",
                "contact_phone": "+380501234567",
                "notes": "Доставити до 12:00",
                "items": [
                    {"menu_item_id": item1_id, "quantity": 30}
                ]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert create_response.status_code == 201
        order_data = create_response.json()
        order_id = order_data["id"]
        assert order_data["status"] == "DRAFT"
        assert order_data["total_portions"] == 30
        
        # 2. Confirm order (DRAFT -> CONFIRMED)
        confirm_response = await client.post(
            f"/api/corporate-orders/{order_id}/confirm",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert confirm_response.status_code == 200
        assert confirm_response.json()["status"] == "CONFIRMED"
        assert confirm_response.json()["confirmed_at"] is not None
        
        # 3. Start preparing (CONFIRMED -> PREPARING)
        preparing_response = await client.put(
            f"/api/corporate-orders/{order_id}/status",
            json={"status": "PREPARING"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert preparing_response.status_code == 200
        assert preparing_response.json()["status"] == "PREPARING"
        
        # 4. Mark as ready (PREPARING -> READY)
        ready_response = await client.put(
            f"/api/corporate-orders/{order_id}/status",
            json={"status": "READY"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert ready_response.status_code == 200
        assert ready_response.json()["status"] == "READY"
        
        # 5. Get order details
        get_response = await client.get(
            f"/api/corporate-orders/{order_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert get_response.status_code == 200
        assert get_response.json()["status"] == "READY"


class TestMealDistributionWorkflow:
    """Tests for meal distribution workflow"""

    @pytest.mark.asyncio
    async def test_meal_distribution_workflow(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test complete meal distribution workflow"""
        # Setup: Create employees
        employees = []
        for i in range(5):
            emp_response = await client.post(
                "/api/employees/",
                json={
                    "personnel_number": f"MEAL{i+1:03d}",
                    "full_name": f"Працівник {i+1}",
                    "position": "Співробітник",
                    "pin_code": f"{1000+i}"
                },
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            employees.append(emp_response.json())
        
        # Setup: Create order
        category_response = await client.post(
            "/api/menu/categories",
            json={"name": "Обіди", "display_order": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        category_id = category_response.json()["id"]
        
        item_response = await client.post(
            "/api/menu/items",
            json={
                "name": "Обід дня",
                "price": 80.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item_id = item_response.json()["id"]
        
        order_date = date.today().isoformat()
        create_response = await client.post(
            "/api/corporate-orders/",
            json={
                "order_date": order_date,
                "organization_name": "ТОВ Компанія",
                "items": [{"menu_item_id": item_id, "quantity": 50}]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        order_id = create_response.json()["id"]
        
        # Confirm and set to READY
        await client.post(
            f"/api/corporate-orders/{order_id}/confirm",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        await client.put(
            f"/api/corporate-orders/{order_id}/status",
            json={"status": "READY"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        # 1. Distribute meals to employees
        distributions = []
        for employee in employees:
            # Verify employee by QR
            verify_response = await client.post(
                "/api/employees/verify/qr",
                json={"qr_code": employee["qr_code"]},
                headers={"Authorization": f"Bearer {cashier_token}"}
            )
            assert verify_response.json()["verified"] is True
            
            # Distribute meal
            dist_response = await client.post(
                f"/api/corporate-orders/{order_id}/distributions",
                json={
                    "employee_id": employee["id"],
                    "verification_method": "QR_CODE",
                    "notes": f"Видано працівнику {employee['full_name']}"
                },
                headers={"Authorization": f"Bearer {cashier_token}"}
            )
            assert dist_response.status_code == 201
            distributions.append(dist_response.json())
        
        # 2. List all distributions
        list_response = await client.get(
            f"/api/corporate-orders/{order_id}/distributions",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert list_response.status_code == 200
        list_data = list_response.json()
        assert list_data["total"] == 5
        
        # 3. Cancel one distribution (mistake)
        cancel_response = await client.post(
            f"/api/corporate-orders/distributions/{distributions[0]['id']}/cancel",
            json={"cancellation_reason": "Помилкова видача"},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert cancel_response.status_code == 200
        assert cancel_response.json()["is_cancelled"] is True
        
        # 4. List distributions excluding cancelled
        list_active_response = await client.get(
            f"/api/corporate-orders/{order_id}/distributions?include_cancelled=false",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert list_active_response.status_code == 200
        assert list_active_response.json()["total"] == 4


class TestBulkEmployeeImport:
    """Tests for bulk employee operations"""

    @pytest.mark.asyncio
    async def test_import_multiple_employees(self, client: AsyncClient, admin_token: str):
        """Test importing multiple employees at once"""
        import_data = {
            "employees": [
                {
                    "personnel_number": f"BULK{i+1:03d}",
                    "full_name": f"Імпортований працівник {i+1}",
                    "position": f"Посада {i+1}",
                    "pin_code": f"{2000+i}"
                }
                for i in range(10)
            ]
        }
        
        response = await client.post(
            "/api/employees/import",
            json=import_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success_count"] == 10
        assert data["failed_count"] == 0
        
        # Verify employees were created
        list_response = await client.get(
            "/api/employees/?search=Імпортований",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert list_response.status_code == 200
        assert list_response.json()["total"] >= 10


class TestWeeklyOrderCreation:
    """Tests for weekly order creation"""

    @pytest.mark.asyncio
    async def test_create_weekly_orders(self, client: AsyncClient, admin_token: str):
        """Test creating orders for entire week"""
        # Setup: Create menu item
        category_response = await client.post(
            "/api/menu/categories",
            json={"name": "Комплекси", "display_order": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        category_id = category_response.json()["id"]
        
        item_response = await client.post(
            "/api/menu/items",
            json={
                "name": "Комплексний обід",
                "price": 85.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item_id = item_response.json()["id"]
        
        # Create weekly orders
        start_date = date.today() + timedelta(days=7)
        # Find next Monday
        while start_date.weekday() != 0:
            start_date += timedelta(days=1)
        
        response = await client.post(
            "/api/corporate-orders/weekly",
            json={
                "start_date": start_date.isoformat(),
                "organization_name": "ТОВ Тижнева компанія",
                "contact_person": "Координатор",
                "contact_phone": "+380501111111",
                "items": [
                    {"menu_item_id": item_id, "quantity": 25}
                ]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["success_count"] == 5  # Monday to Friday
        assert len(data["created_orders"]) == 5


class TestCorporateOrderErrorHandling:
    """Tests for error handling in corporate orders"""

    @pytest.mark.asyncio
    async def test_cannot_update_confirmed_order(self, client: AsyncClient, admin_token: str):
        """Test that confirmed orders cannot be updated"""
        # Create and confirm order
        category_response = await client.post(
            "/api/menu/categories",
            json={"name": "Категорія", "display_order": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        category_id = category_response.json()["id"]
        
        item_response = await client.post(
            "/api/menu/items",
            json={
                "name": "Страва",
                "price": 50.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item_id = item_response.json()["id"]
        
        order_date = (date.today() + timedelta(days=1)).isoformat()
        create_response = await client.post(
            "/api/corporate-orders/",
            json={
                "order_date": order_date,
                "organization_name": "Організація",
                "items": [{"menu_item_id": item_id, "quantity": 10}]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"/api/corporate-orders/{order_id}/confirm",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        # Try to update
        response = await client.put(
            f"/api/corporate-orders/{order_id}",
            json={"organization_name": "Нова назва"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_duplicate_meal_distribution_prevention(
        self, client: AsyncClient, admin_token: str, cashier_token: str
    ):
        """Test that same employee cannot receive meal twice"""
        # Create employee and order
        emp_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "DUP001",
                "full_name": "Працівник",
                "position": "Тестова"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        employee_id = emp_response.json()["id"]
        
        category_response = await client.post(
            "/api/menu/categories",
            json={"name": "Категорія", "display_order": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        category_id = category_response.json()["id"]
        
        item_response = await client.post(
            "/api/menu/items",
            json={
                "name": "Обід",
                "price": 60.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item_id = item_response.json()["id"]
        
        order_date = date.today().isoformat()
        create_response = await client.post(
            "/api/corporate-orders/",
            json={
                "order_date": order_date,
                "organization_name": "Організація",
                "items": [{"menu_item_id": item_id, "quantity": 50}]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"/api/corporate-orders/{order_id}/confirm",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        await client.put(
            f"/api/corporate-orders/{order_id}/status",
            json={"status": "READY"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        # First distribution
        response1 = await client.post(
            f"/api/corporate-orders/{order_id}/distributions",
            json={"employee_id": employee_id, "verification_method": "QR_CODE"},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        assert response1.status_code == 201
        
        # Second distribution (should fail)
        response2 = await client.post(
            f"/api/corporate-orders/{order_id}/distributions",
            json={"employee_id": employee_id, "verification_method": "QR_CODE"},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        assert response2.status_code == 400


class TestCorporateOrderStatistics:
    """Tests for corporate order statistics"""

    @pytest.mark.asyncio
    async def test_order_statistics(self, client: AsyncClient, admin_token: str):
        """Test order statistics calculation"""
        # Create some test orders
        category_response = await client.post(
            "/api/menu/categories",
            json={"name": "Статистика", "display_order": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        category_id = category_response.json()["id"]
        
        item_response = await client.post(
            "/api/menu/items",
            json={
                "name": "Обід для статистики",
                "price": 70.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item_id = item_response.json()["id"]
        
        # Create orders
        for i in range(3):
            order_date = (date.today() + timedelta(days=i)).isoformat()
            await client.post(
                "/api/corporate-orders/",
                json={
                    "order_date": order_date,
                    "organization_name": f"Компанія {i+1}",
                    "items": [{"menu_item_id": item_id, "quantity": 20 + i*5}]
                },
                headers={"Authorization": f"Bearer {admin_token}"}
            )
        
        # Get statistics
        response = await client.get(
            "/api/corporate-orders/statistics/summary",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_orders"] >= 3
        assert data["total_portions"] >= 75  # 20 + 25 + 30
