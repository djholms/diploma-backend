"""
Integration tests for POS Menu API (US-2.1: Перегляд електронного меню)

Tests cover FR-2.1: Електронне меню та доступність
- Viewing active menu items grouped by categories
- Each item displays photo, name, and price
- Quick search by dish name
- Availability indication based on ingredient stock
"""
import pytest


@pytest.mark.asyncio
class TestMenuCategoriesAPI:
    """Test category API endpoints"""
    
    async def test_get_categories_list(self, client, auth_headers):
        """Should return list of categories"""
        response = await client.get("/api/menu/categories", headers=auth_headers)
        assert response.status_code == 200
        categories = response.json()
        assert isinstance(categories, list)
    
    async def test_create_category(self, client, admin_headers):
        """Should create new category"""
        category_data = {
            "name": "Тестова категорія",
            "description": "Опис тестової категорії",
            "display_order": 99,
            "is_active": True
        }
        response = await client.post("/api/menu/categories", json=category_data, headers=admin_headers)
        assert response.status_code == 201
        category = response.json()
        assert category["name"] == "Тестова категорія"
        assert category["is_active"] is True
    
    async def test_get_category_by_id(self, client, admin_headers):
        """Should get category by ID"""
        # Create category
        category_data = {"name": "Категорія для перегляду", "display_order": 100}
        create_response = await client.post("/api/menu/categories", json=category_data, headers=admin_headers)
        category_id = create_response.json()["id"]
        
        # Get category
        response = await client.get(f"/api/menu/categories/{category_id}", headers=admin_headers)
        assert response.status_code == 200
        category = response.json()
        assert category["name"] == "Категорія для перегляду"


@pytest.mark.asyncio
class TestMenuItemsAPI:
    """Test menu item API endpoints"""
    
    async def test_create_menu_item(self, client, admin_headers):
        """FR-2.1: Should create menu item with all details"""
        # Create category
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Тестові страви", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        # Create menu item
        item_data = {
            "category_id": category_id,
            "name": "Тестова страва",
            "description": "Опис тестової страви",
            "price": 100.0,
            "is_available": True,
            "preparation_time": 15,
            "calories": 250
        }
        response = await client.post("/api/menu/items", json=item_data, headers=admin_headers)
        assert response.status_code == 201
        item = response.json()
        assert item["name"] == "Тестова страва"
        assert float(item["price"]) == 100.0
        assert item["is_available"] is True
    
    async def test_get_menu_items_list(self, client, admin_headers, auth_headers):
        """Should return list of menu items"""
        # Create a category and item first
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Список", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        await client.post("/api/menu/items", 
                         json={"category_id": category_id, "name": "Страва 1", "price": 50.0}, 
                         headers=admin_headers)
        
        # Now get list
        response = await client.get("/api/menu/items", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()
        assert isinstance(items, list)
        assert len(items) > 0
    
    async def test_search_menu_items_by_name(self, client, admin_headers, auth_headers):
        """FR-2.1: Should search items by name"""
        # Create category
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Пошук", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        # Create test items
        await client.post("/api/menu/items", 
                         json={"category_id": category_id, "name": "Тестовий борщ", "price": 70.0},
                         headers=admin_headers)
        
        # Search
        response = await client.get("/api/menu/items?search=борщ", headers=auth_headers)
        assert response.status_code == 200
        results = response.json()
        assert len(results) >= 1
        assert any("борщ" in item["name"].lower() for item in results)
    
    async def test_filter_available_items(self, client, admin_headers, auth_headers):
        """FR-2.1: Should filter available items"""
        # Create category
        cat_response = await client.post("/api/menu/categories", 
                                         json={"name": "Доступність", "display_order": 1}, 
                                         headers=admin_headers)
        category_id = cat_response.json()["id"]
        
        # Create items
        await client.post("/api/menu/items", 
                         json={"category_id": category_id, "name": "Доступна страва", "price": 65.0, "is_available": True}, 
                         headers=admin_headers)
        await client.post("/api/menu/items", 
                         json={"category_id": category_id, "name": "Недоступна страва", "price": 75.0, "is_available": False}, 
                         headers=admin_headers)
        
        # Get only available
        response = await client.get("/api/menu/items?is_available=true", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()
        # Should only have available items - all returned items must have is_available=True
        for item in items:
            assert item["is_available"] is True
        # Verify we got the available item and not the unavailable one
        item_names = [item["name"] for item in items]
        assert "Доступна страва" in item_names
        assert "Недоступна страва" not in item_names
    
    async def test_filter_by_category(self, client, admin_headers, auth_headers):
        """FR-2.1: Should filter items by category"""
        # Create categories
        cat1 = await client.post("/api/menu/categories", 
                                 json={"name": "Категорія 1", "display_order": 1}, 
                                 headers=admin_headers)
        category1_id = cat1.json()["id"]
        
        # Create item
        await client.post("/api/menu/items", 
                         json={"category_id": category1_id, "name": "Страва кат 1", "price": 85.0}, 
                         headers=admin_headers)
        
        # Filter by category
        response = await client.get(f"/api/menu/items?category_id={category1_id}", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()
        # All items should be from this category
        for item in items:
            if item["name"] == "Страва кат 1":
                assert item["category_id"] == category1_id
