"""
Integration tests for POS Payment API (US-2.3: Прийняття оплати та друк чека)

Tests cover FR-2.3: Оплата, фіскалізація, чек
- Payment method selection (cash, card)
- Change calculation for cash payments
- Receipt printing after successful payment
- Receipt storage in system
- Unique receipt/order number assignment
"""
import pytest


@pytest.mark.asyncio
class TestPaymentCreationAPI:
    """Test payment creation API"""
    
    async def test_create_cash_payment(self, client, admin_headers, cashier_headers):
        """FR-2.3: Should create cash payment with change calculation"""
        # Create order
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Оплата готівкою", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва для готівки", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        order_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order_id = order_response.json()["id"]
        
        # Create cash payment
        payment_data = {
            "payment_method": "cash",
            "amount_received": 100.0
        }
        response = await client.post(f"/api/orders/{order_id}/payment", 
                                     json=payment_data, 
                                     headers=cashier_headers)
        assert response.status_code == 201
        payment = response.json()
        
        assert payment["payment_method"] == "cash"
        assert float(payment["amount"]) == 65.0
        assert float(payment["amount_received"]) == 100.0
        assert float(payment["change_amount"]) == 35.0
        assert "receipt_number" in payment
    
    async def test_create_card_payment(self, client, admin_headers, cashier_headers):
        """FR-2.3: Should create card payment"""
        # Create order
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Оплата карткою", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва для картки", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        order_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order_id = order_response.json()["id"]
        
        # Create card payment
        payment_data = {"payment_method": "card"}
        response = await client.post(f"/api/orders/{order_id}/payment", 
                                     json=payment_data, 
                                     headers=cashier_headers)
        assert response.status_code == 201
        payment = response.json()
        
        assert payment["payment_method"] == "card"
        assert float(payment["amount"]) == 65.0
        assert payment["amount_received"] is None
        assert float(payment["change_amount"]) == 0.0
        assert "receipt_number" in payment
    
    async def test_payment_insufficient_amount(self, client, admin_headers, cashier_headers):
        """Should reject payment with insufficient amount"""
        # Create order
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Недостатньо", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Дорога страва", "price": 100.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        order_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order_id = order_response.json()["id"]
        
        # Try insufficient payment
        payment_data = {
            "payment_method": "cash",
            "amount_received": 50.0
        }
        response = await client.post(f"/api/orders/{order_id}/payment", 
                                     json=payment_data, 
                                     headers=cashier_headers)
        assert response.status_code == 400
    
    async def test_unique_receipt_number(self, client, admin_headers, cashier_headers):
        """FR-2.3: Should generate unique receipt numbers"""
        # Create category and item
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Унікальність", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва унікальності", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        # Create two orders
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        
        order1_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order1_id = order1_response.json()["id"]
        payment1_response = await client.post(f"/api/orders/{order1_id}/payment", 
                                              json={"payment_method": "cash", "amount_received": 100.0}, 
                                              headers=cashier_headers)
        receipt1 = payment1_response.json()["receipt_number"]
        
        order2_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order2_id = order2_response.json()["id"]
        payment2_response = await client.post(f"/api/orders/{order2_id}/payment", 
                                              json={"payment_method": "card"}, 
                                              headers=cashier_headers)
        receipt2 = payment2_response.json()["receipt_number"]
        
        assert receipt1 != receipt2


@pytest.mark.asyncio
class TestReceiptsAPI:
    """Test receipt retrieval API"""
    
    async def test_get_receipt(self, client, admin_headers, cashier_headers):
        """FR-2.3: Should retrieve receipt with all details"""
        # Create order
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Чеки", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Страва чеку", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 2}]}
        order_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order_id = order_response.json()["id"]
        
        payment_data = {"payment_method": "cash", "amount_received": 150.0}
        await client.post(f"/api/orders/{order_id}/payment", 
                         json=payment_data, 
                         headers=cashier_headers)
        
        # Get receipt
        response = await client.get(f"/api/orders/{order_id}/receipt", headers=cashier_headers)
        assert response.status_code == 200
        receipt = response.json()
        
        assert "order_number" in receipt
        assert "receipt_number" in receipt
        assert receipt["payment_method"] == "cash"
        assert "items" in receipt
    
    async def test_receipt_not_available_before_payment(self, client, admin_headers, cashier_headers):
        """Should not generate receipt before payment"""
        # Create order
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Без чеку", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        item_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Неоплачена страва", "price": 65.0}, 
                                         headers=admin_headers)
        item_id = item_response.json()["id"]
        
        order_data = {"items": [{"menu_item_id": item_id, "quantity": 1}]}
        order_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        order_id = order_response.json()["id"]
        
        # Try to get receipt
        response = await client.get(f"/api/orders/{order_id}/receipt", headers=cashier_headers)
        assert response.status_code == 404


@pytest.mark.asyncio
class TestCompletePOSWorkflow:
    """Test complete POS workflow"""
    
    async def test_complete_pos_workflow(self, client, admin_headers, cashier_headers):
        """Test complete POS workflow: menu → order → payment → receipt"""
        # 1. Create menu
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Повний робочий процес", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        soup_response = await client.post("/api/menu/items", 
                                         json={"category_id": category_id, "name": "Суп робочого процесу", "price": 65.0}, 
                                         headers=admin_headers)
        soup_id = soup_response.json()["id"]
        
        salad_response = await client.post("/api/menu/items", 
                                          json={"category_id": category_id, "name": "Салат робочого процесу", "price": 85.0}, 
                                          headers=admin_headers)
        salad_id = salad_response.json()["id"]
        
        # 2. Browse menu
        menu_response = await client.get("/api/menu/items", headers=cashier_headers)
        assert menu_response.status_code == 200
        
        # 3. Create order with discount
        order_data = {
            "items": [
                {"menu_item_id": soup_id, "quantity": 1},
                {"menu_item_id": salad_id, "quantity": 1}
            ],
            "discount_amount": 10.0,
            "discount_reason": "Тестова акція",
            "notes": "З собою"
        }
        order_response = await client.post("/api/orders", json=order_data, headers=cashier_headers)
        assert order_response.status_code == 201
        order = order_response.json()
        order_id = order["id"]
        
        # 65 + 85 = 150, minus 10 = 140
        assert float(order["subtotal"]) == 150.0
        assert float(order["discount_amount"]) == 10.0
        assert float(order["total_amount"]) == 140.0
        
        # 4. Process payment
        payment_data = {
            "payment_method": "cash",
            "amount_received": 200.0
        }
        payment_response = await client.post(f"/api/orders/{order_id}/payment", 
                                            json=payment_data, 
                                            headers=cashier_headers)
        assert payment_response.status_code == 201
        payment = payment_response.json()
        assert float(payment["change_amount"]) == 60.0
        
        # 5. Get receipt
        receipt_response = await client.get(f"/api/orders/{order_id}/receipt", headers=cashier_headers)
        assert receipt_response.status_code == 200
        receipt = receipt_response.json()
        
        assert receipt["order_number"] == order["order_number"]
        assert receipt["receipt_number"] is not None
        assert receipt["payment_method"] == "cash"
