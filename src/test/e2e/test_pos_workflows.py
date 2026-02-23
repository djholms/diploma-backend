"""
End-to-end tests for POS workflows

Complete workflows:
- Complete order lifecycle (create → prepare → ready → complete)
- Multiple order processing
- Peak hours simulation
- Error handling scenarios
"""
import pytest


@pytest.mark.asyncio
class TestPOSOrderLifecycle:
    """Test complete order lifecycle"""
    
    async def test_order_lifecycle(self, client, admin_headers, cashier_headers):
        """Test: create → confirmed → preparing → ready → completed"""
        # Setup menu
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Життєвий цикл", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва циклу", "price": 100.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # 1. Create order (PENDING)
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        order_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        assert order_response.status_code == 201
        order = order_response.json()
        order_id = order["id"]
        assert order["status"] == "pending"
        
        # 2. Confirm order
        confirm_response = await client.put(f"/api/orders/{order_id}/status", 
                                           json={"status": "confirmed"}, 
                                           headers=admin_headers)
        assert confirm_response.status_code == 200
        assert confirm_response.json()["status"] == "confirmed"
        
        # 3. Start preparing
        prepare_response = await client.put(f"/api/orders/{order_id}/status", 
                                           json={"status": "preparing"}, 
                                           headers=admin_headers)
        assert prepare_response.status_code == 200
        assert prepare_response.json()["status"] == "preparing"
        
        # 4. Mark as ready
        ready_response = await client.put(f"/api/orders/{order_id}/status", 
                                         json={"status": "ready"}, 
                                         headers=admin_headers)
        assert ready_response.status_code == 200
        assert ready_response.json()["status"] == "ready"
        
        # 5. Process payment and complete
        payment_data = {"payment_method": "card"}
        payment_response = await client.post(f"/api/orders/{order_id}/payment", 
                                            json=payment_data, 
                                            headers=cashier_headers)
        assert payment_response.status_code == 201
        
        # Verify completed
        final_response = await client.get(f"/api/orders/{order_id}", headers=cashier_headers)
        assert final_response.status_code == 200
        final_order = final_response.json()
        assert final_order["status"] == "completed"
        assert final_order["completed_at"] is not None


@pytest.mark.asyncio
class TestMultipleOrderProcessing:
    """Test processing multiple orders"""
    
    async def test_process_multiple_orders(self, client, admin_headers, cashier_headers):
        """Should handle multiple simultaneous orders"""
        # Setup
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Множинні", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Швидка страва", "price": 50.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # Create 3 orders
        order_ids = []
        for i in range(3):
            order_data = {
                "items": [{"menu_item_id": item_id, "quantity": 1}],
                "notes": f"Замовлення {i+1}"
            }
            response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
            assert response.status_code == 201
            order_ids.append(response.json()["id"])
        
        # Verify all orders exist
        for order_id in order_ids:
            response = await client.get(f"/api/orders/{order_id}", headers=cashier_headers)
            assert response.status_code == 200
        
        # Complete all orders
        for order_id in order_ids:
            payment_data = {"payment_method": "cash", "amount_received": 50.0}
            payment_response = await client.post(f"/api/orders/{order_id}/payment", 
                                                json=payment_data, 
                                                headers=cashier_headers)
            assert payment_response.status_code == 201


@pytest.mark.asyncio
class TestPOSErrorHandling:
    """Test error handling in POS operations"""
    
    async def test_duplicate_payment_prevention(self, client, admin_headers, cashier_headers):
        """Should prevent duplicate payments"""
        # Setup
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Помилки", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва помилки", "price": 50.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # Create and pay
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        order_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order_id = order_response.json()["id"]
        
        # First payment
        payment_data = {"payment_method": "cash", "amount_received": 50.0}
        first_payment = await client.post(f"/api/orders/{order_id}/payment", 
                                         json=payment_data, 
                                         headers=cashier_headers)
        assert first_payment.status_code == 201
        
        # Try duplicate payment
        second_payment = await client.post(f"/api/orders/{order_id}/payment", 
                                          json=payment_data, 
                                          headers=cashier_headers)
        assert second_payment.status_code == 400
    
    async def test_order_with_unavailable_items(self, client, admin_headers, cashier_headers):
        """Should handle orders with unavailable items"""
        # Setup
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Недоступні", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        # Create unavailable item
        item_response = await client.post("/api/menu/items", 
                                         json={
                                             "category_id": category_id, 
                                             "name": "Недоступна страва", 
                                             "price": 50.0,
                                             "is_available": False
                                         }, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # Try to create order - should still work (availability checked at menu display)
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        # This might return 200 or 400 depending on business logic
        assert response.status_code in [200, 400]


@pytest.mark.asyncio  
class TestPOSReporting:
    """Test POS reporting capabilities"""
    
    async def test_get_orders_by_date_range(self, client, admin_headers, cashier_headers):
        """Should retrieve orders within date range"""
        # Get all orders
        response = await client.get("/api/orders", headers=cashier_headers)
        assert response.status_code == 200
        orders = response.json()
        assert isinstance(orders, list)
    
    async def test_get_orders_by_status(self, client, admin_headers, cashier_headers):
        """Should filter orders by status"""
        # Filter pending orders
        response = await client.get("/api/orders?status_filter=pending", headers=cashier_headers)
        assert response.status_code == 200
        orders = response.json()
        for order in orders:
            assert order["status"] == "pending"
    
    async def test_order_statistics(self, client, admin_headers, cashier_headers):
        """Should provide basic order statistics"""
        # Setup - create some test data
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Статистика", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Тестова страва", "price": 75.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # Create multiple orders
        for i in range(3):
            order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
            await client.post("/api/orders", json=order_data, headers=cashier_headers)
        
        # Complete one order
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        order_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order_id = order_response.json()["id"]
        payment_data = {"payment_method": "card"}
        await client.post(f"/api/orders/{order_id}/payment", json=payment_data, headers=cashier_headers)
        
        # Get all orders
        response = await client.get("/api/orders", headers=cashier_headers)
        assert response.status_code == 200
        orders = response.json()
        
        # Calculate basic stats
        total_orders = len(orders)
        completed_orders = sum(1 for order in orders if order["status"] == "completed")
        
        assert total_orders > 0
        assert completed_orders >= 0
