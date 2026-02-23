"""
Integration tests for Corporate Orders API.
Tests corporate order CRUD, meal distribution, and statistics.
"""
import pytest
from httpx import AsyncClient
from datetime import date, timedelta


class TestCorporateOrderCreationAPI:
    """Tests for corporate order creation"""

    @pytest.mark.asyncio
    async def test_create_order(self, client: AsyncClient, admin_token: str):
        """Test creating a new corporate order"""
        # Create category and menu items first
        category_response = await client.post(
            "/api/menu/categories",
            json={
                "name": "Перші страви",
                "description": "Супи та бульйони",
                "display_order": 1
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        category_id = category_response.json()["id"]
        
        item1_response = await client.post(
            "/api/menu/items",
            json={
                "name": "Борщ український",
                "description": "З м'ясом",
                "price": 45.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item1_id = item1_response.json()["id"]
        
        item2_response = await client.post(
            "/api/menu/items",
            json={
                "name": "Котлета з пюре",
                "description": "Домашня",
                "price": 65.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item2_id = item2_response.json()["id"]
        
        # Create corporate order
        order_date = (date.today() + timedelta(days=1)).isoformat()
        response = await client.post(
            "/api/corporate-orders/",
            json={
                "order_date": order_date,
                "organization_name": "ТОВ Тестова компанія",
                "contact_person": "Іван Петренко",
                "contact_phone": "+380501234567",
                "notes": "Доставити до 12:00",
                "items": [
                    {"menu_item_id": item1_id, "quantity": 20},
                    {"menu_item_id": item2_id, "quantity": 15}
                ]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["organization_name"] == "ТОВ Тестова компанія"
        assert data["contact_person"] == "Іван Петренко"
        assert data["status"] == "DRAFT"
        assert data["total_portions"] == 35
        assert float(data["total_amount"]) == 45.00 * 20 + 65.00 * 15
        assert len(data["items"]) == 2
        assert "order_number" in data

    @pytest.mark.asyncio
    async def test_create_order_calculates_totals(self, client: AsyncClient, admin_token: str):
        """Test that order automatically calculates totals"""
        # Create menu item
        category_response = await client.post(
            "/api/menu/categories",
            json={"name": "Тестова категорія", "display_order": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        category_id = category_response.json()["id"]
        
        item_response = await client.post(
            "/api/menu/items",
            json={
                "name": "Тестова страва",
                "price": 50.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item_id = item_response.json()["id"]
        
        order_date = (date.today() + timedelta(days=1)).isoformat()
        response = await client.post(
            "/api/corporate-orders/",
            json={
                "order_date": order_date,
                "organization_name": "Тестова організація",
                "items": [
                    {"menu_item_id": item_id, "quantity": 10}
                ]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["total_portions"] == 10
        assert float(data["total_amount"]) == 500.00


class TestCorporateOrderListAPI:
    """Tests for listing corporate orders"""

    @pytest.mark.asyncio
    async def test_list_orders(self, client: AsyncClient, admin_token: str):
        """Test listing all corporate orders"""
        response = await client.get(
            "/api/corporate-orders/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "orders" in data
        assert "total" in data
        assert "page" in data

    @pytest.mark.asyncio
    async def test_filter_orders_by_status(self, client: AsyncClient, admin_token: str):
        """Test filtering orders by status"""
        # Create test order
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
                "price": 40.00,
                "category_id": category_id,
                "is_available": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        item_id = item_response.json()["id"]
        
        order_date = (date.today() + timedelta(days=1)).isoformat()
        await client.post(
            "/api/corporate-orders/",
            json={
                "order_date": order_date,
                "organization_name": "Організація для фільтру",
                "items": [{"menu_item_id": item_id, "quantity": 5}]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        response = await client.get(
            "/api/corporate-orders/?status=DRAFT",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert all(order["status"] == "DRAFT" for order in data["orders"])

    @pytest.mark.asyncio
    async def test_filter_orders_by_date_range(self, client: AsyncClient, admin_token: str):
        """Test filtering orders by date range"""
        target_date = date.today() + timedelta(days=7)
        
        response = await client.get(
            f"/api/corporate-orders/?order_date_from={target_date.isoformat()}&order_date_to={target_date.isoformat()}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "orders" in data


class TestCorporateOrderManagementAPI:
    """Tests for corporate order management"""

    @pytest.mark.asyncio
    async def test_get_order_by_id(self, client: AsyncClient, admin_token: str):
        """Test retrieving order by ID"""
        # Create order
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
                "price": 40.00,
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
                "organization_name": "Організація для перегляду",
                "items": [{"menu_item_id": item_id, "quantity": 5}]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        order_id = create_response.json()["id"]
        
        response = await client.get(
            f"/api/corporate-orders/{order_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == order_id
        assert data["organization_name"] == "Організація для перегляду"

    @pytest.mark.asyncio
    async def test_update_draft_order(self, client: AsyncClient, admin_token: str):
        """Test updating draft order"""
        # Create order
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
                "price": 40.00,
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
                "organization_name": "Стара назва",
                "items": [{"menu_item_id": item_id, "quantity": 5}]
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        order_id = create_response.json()["id"]
        
        response = await client.put(
            f"/api/corporate-orders/{order_id}",
            json={
                "organization_name": "Нова назва",
                "contact_person": "Новий контакт"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["organization_name"] == "Нова назва"
        assert data["contact_person"] == "Новий контакт"

    @pytest.mark.asyncio
    async def test_confirm_order(self, client: AsyncClient, admin_token: str):
        """Test confirming order"""
        # Create order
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
                "price": 40.00,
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
        
        response = await client.post(
            f"/api/corporate-orders/{order_id}/confirm",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "CONFIRMED"
        assert data["confirmed_at"] is not None

    @pytest.mark.asyncio
    async def test_update_order_status(self, client: AsyncClient, admin_token: str):
        """Test updating order status through workflow"""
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
                "price": 40.00,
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
        
        # Update to PREPARING
        response = await client.put(
            f"/api/corporate-orders/{order_id}/status",
            json={"status": "PREPARING"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "PREPARING"

    @pytest.mark.asyncio
    async def test_cancel_order(self, client: AsyncClient, admin_token: str):
        """Test cancelling order"""
        # Create order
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
                "price": 40.00,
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
        
        response = await client.post(
            f"/api/corporate-orders/{order_id}/cancel",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "CANCELLED"


class TestMealDistributionAPI:
    """Tests for meal distribution"""

    @pytest.mark.asyncio
    async def test_distribute_meal(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test distributing meal to employee"""
        # Create employee
        emp_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "DIST001",
                "full_name": "Працівник для харчування",
                "position": "Інженер"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        employee_id = emp_response.json()["id"]
        
        # Create order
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
        
        # Distribute meal
        response = await client.post(
            f"/api/corporate-orders/{order_id}/distributions",
            json={
                "employee_id": employee_id,
                "verification_method": "QR_CODE",
                "notes": "Видано"
            },
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["employee_id"] == employee_id
        assert data["is_cancelled"] is False

    @pytest.mark.asyncio
    async def test_list_distributions(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test listing distributions for order"""
        # Create employee and order
        emp_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "LIST001",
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
        
        # Distribute
        await client.post(
            f"/api/corporate-orders/{order_id}/distributions",
            json={"employee_id": employee_id, "verification_method": "QR_CODE"},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        # List distributions
        response = await client.get(
            f"/api/corporate-orders/{order_id}/distributions",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    @pytest.mark.asyncio
    async def test_cancel_distribution(self, client: AsyncClient, admin_token: str, cashier_token: str):
        """Test cancelling meal distribution"""
        # Create employee and order
        emp_response = await client.post(
            "/api/employees/",
            json={
                "personnel_number": "CANC001",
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
        
        # Distribute
        dist_response = await client.post(
            f"/api/corporate-orders/{order_id}/distributions",
            json={"employee_id": employee_id, "verification_method": "QR_CODE"},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        distribution_id = dist_response.json()["id"]
        
        # Cancel
        response = await client.post(
            f"/api/corporate-orders/distributions/{distribution_id}/cancel",
            json={"cancellation_reason": "Помилка"},
            headers={"Authorization": f"Bearer {cashier_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_cancelled"] is True
        assert data["cancellation_reason"] == "Помилка"


class TestCorporateOrderStatisticsAPI:
    """Tests for corporate order statistics"""

    @pytest.mark.asyncio
    async def test_get_statistics(self, client: AsyncClient, admin_token: str):
        """Test retrieving order statistics"""
        response = await client.get(
            "/api/corporate-orders/statistics/summary",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "total_orders" in data
        assert "total_portions" in data
        assert "total_amount" in data
