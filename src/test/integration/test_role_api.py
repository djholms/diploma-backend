"""Integration tests for role endpoints"""
import pytest


@pytest.mark.asyncio
class TestRoleEndpoints:
    """Test role API endpoints"""
    
    async def test_get_roles_as_admin(self, client, admin_headers, test_role, admin_role):
        """Test getting roles list as admin"""
        response = await client.get(
            "/api/roles",
            headers=admin_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2
    
    async def test_get_roles_as_regular_user(self, client, auth_headers):
        """Test getting roles as regular user (should fail)"""
        response = await client.get(
            "/api/roles",
            headers=auth_headers
        )
        
        assert response.status_code == 403
    
    async def test_get_roles_unauthenticated(self, client):
        """Test getting roles without authentication"""
        response = await client.get("/api/roles")
        
        assert response.status_code == 401
    
    async def test_get_role_by_id_as_admin(self, client, admin_headers, test_role):
        """Test getting specific role by ID as admin"""
        response = await client.get(
            f"/api/roles/{test_role.id}",
            headers=admin_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_role.id
        assert data["name"] == test_role.name
    
    async def test_get_nonexistent_role(self, client, admin_headers):
        """Test getting nonexistent role"""
        response = await client.get(
            "/api/roles/99999",
            headers=admin_headers
        )
        
        assert response.status_code == 404
    
    async def test_create_role_as_admin(self, client, admin_headers):
        """Test creating role as admin"""
        response = await client.post(
            "/api/roles",
            headers=admin_headers,
            json={
                "name": "new_role",
                "description": "New Role Description",
                "is_active": True
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "new_role"
        assert data["description"] == "New Role Description"
    
    async def test_create_role_as_regular_user(self, client, auth_headers):
        """Test creating role as regular user (should fail)"""
        response = await client.post(
            "/api/roles",
            headers=auth_headers,
            json={
                "name": "new_role",
                "description": "Test"
            }
        )
        
        assert response.status_code == 403
    
    async def test_create_role_duplicate_name(self, client, admin_headers, test_role):
        """Test creating role with duplicate name"""
        response = await client.post(
            "/api/roles",
            headers=admin_headers,
            json={
                "name": test_role.name,
                "description": "Duplicate"
            }
        )
        
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]
    
    async def test_update_role_as_admin(self, client, admin_headers, test_role):
        """Test updating role as admin"""
        response = await client.put(
            f"/api/roles/{test_role.id}",
            headers=admin_headers,
            json={
                "description": "Updated Description",
                "is_active": False
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["description"] == "Updated Description"
        assert data["is_active"] is False
    
    async def test_update_role_as_regular_user(self, client, auth_headers, test_role):
        """Test updating role as regular user (should fail)"""
        response = await client.put(
            f"/api/roles/{test_role.id}",
            headers=auth_headers,
            json={"description": "Hacked"}
        )
        
        assert response.status_code == 403
    
    async def test_delete_role_as_admin(self, client, admin_headers, test_role):
        """Test deleting role as admin"""
        response = await client.delete(
            f"/api/roles/{test_role.id}",
            headers=admin_headers
        )
        
        assert response.status_code == 200
        
        # Verify deletion
        get_response = await client.get(
            f"/api/roles/{test_role.id}",
            headers=admin_headers
        )
        assert get_response.status_code == 404
    
    async def test_delete_role_as_regular_user(self, client, auth_headers, test_role):
        """Test deleting role as regular user (should fail)"""
        response = await client.delete(
            f"/api/roles/{test_role.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 403
