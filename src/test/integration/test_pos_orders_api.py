"""
Integration tests for POS Orders API (US-2.2: Оформлення замовлення)

Tests cover FR-2.2: Оформлення замовлення
- Adding items to cart with quantity
- Changing item quantity in cart
- Removing items from cart
- Automatic total calculation
- Applying discounts (fixed amount or percentage)
- Displaying subtotal, discount, final total
- Adding order comments
"""
import pytest


@pytest.mark.asyncio
class TestOrderCreationAPI:
    """Test order creation API"""
    
    async def test_create_order(self, client, admin_headers, cashier_headers):
        """FR-2.2: Should create order with items"""
        # Create menu items
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Замовлення", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item1_response = await client.post("/api/menu/items", 
                                          json={"category_id": category_id, "name": "Страва 1", "price": 65.0}, 
                                          headers=admin_headers)
        item1_id = item1_response.json()["id"]
        
        item2_response = await client.post("/api/menu/items", 
                                          json={"category_id": category_id, "name": "Страва 2", "price": 85.0}, 
                                          headers=admin_headers)
        item2_id = item2_response.json()["id"]
        
        # Create order
        order_data = {
            "items": [
                {"menu_item_id": item1_id, "quantity": 2, "notes": "Без спецій"},
                {"menu_item_id": item2_id, "quantity": 1}
            ]
        }
        response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        assert response.status_code == 201
        order = response.json()
        assert "order_number" in order
        assert len(order["items"]) == 2
        assert order["status"] == "pending"
    
    async def test_order_automatic_calculation(self, client, admin_headers, cashier_headers):
        """FR-2.2: Should automatically calculate totals"""
        # Create item
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Обчислення", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва для обчислень", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # Create order with quantity 3
        order_data = {
            "items": [{"menu_item_id": item_id, "quantity": 3}]
        }
        response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        assert response.status_code == 201
        order = response.json()
        
        # 65 * 3 = 195
        assert float(order["subtotal"]) == 195.0
        assert float(order["total_amount"]) == 195.0
    
    async def test_apply_fixed_discount(self, client, admin_headers, cashier_headers):
        """FR-2.2: Should apply fixed discount"""
        # Create item
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Знижки", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва зі знижкою", "price": 100.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # Create order with discount
        order_data = {
            "items": [{"menu_item_id": item_id, "quantity": 1}],
            "discount_amount": 10.0,
            "discount_reason": "Промо акція"
        }
        response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        assert response.status_code == 201
        order = response.json()
        
        assert float(order["subtotal"]) == 100.0
        assert float(order["discount_amount"]) == 10.0
        assert float(order["total_amount"]) == 90.0
    
    async def test_order_with_notes(self, client, admin_headers, cashier_headers):
        """FR-2.2: Should add comments to order"""
        # Create item
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Нотатки", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва з нотатками", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # Create order with notes
        order_data = {
            "items": [{"menu_item_id": item_id, "quantity": 1, "notes": "Без цибулі"}],
            "notes": "З собою"
        }
        response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        assert response.status_code == 201
        order = response.json()
        
        assert order["notes"] == "З собою"
        assert order["items"][0]["notes"] == "Без цибулі"


@pytest.mark.asyncio
class TestOrderManagementAPI:
    """Test order listing and status updates"""
    
    async def test_get_orders_list(self, client, cashier_headers):
        """Should get list of orders"""
        response = await client.get("/api/orders", headers=cashier_headers)
        assert response.status_code == 200
        orders = response.json()
        assert isinstance(orders, list)
    
    async def test_get_order_by_id(self, client, admin_headers, cashier_headers):
        """Should get order details by ID"""
        # Create order
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Перегляд", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва перегляду", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        create_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order_id = create_response.json()["id"]
        
        # Get order
        response = await client.get(f"/api/orders/{order_id}", headers=cashier_headers)
        assert response.status_code == 200
        order = response.json()
        assert order["id"] == order_id
    
    async def test_update_order_status(self, client, admin_headers, cashier_headers):
        """Should update order status"""
        # Create order
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Статус", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва статусу", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        create_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order_id = create_response.json()["id"]
        
        # Update status (requires manager/admin role)
        response = await client.put(f"/api/orders/{order_id}/status", 
                                    json={"status": "confirmed"}, 
                                    headers=admin_headers)
        assert response.status_code == 200
        order = response.json()
        assert order["status"] == "confirmed"
    
    async def test_filter_orders_by_status(self, client, admin_headers, cashier_headers):
        """Should filter orders by status"""
        # Create item
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Фільтр", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва фільтру", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # Create pending order
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        await client.post("/api/orders", json=order_data, headers=cashier_headers)
        
        # Filter by pending
        response = await client.get("/api/orders?status_filter=pending", headers=cashier_headers)
        assert response.status_code == 200
        orders = response.json()
        # At least one order should be pending
        assert any(order["status"] == "pending" for order in orders)
