"""Integration tests for user endpoints"""
import pytest


@pytest.mark.asyncio
class TestUserEndpoints:
    """Test user API endpoints"""
    
    async def test_get_users_authenticated(self, client, auth_headers, test_user):
        """Test getting users list with authentication"""
        response = await client.get(
            "/api/users",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert any(u["username"] == "testuser" for u in data)
    
    async def test_get_users_unauthenticated(self, client):
        """Test getting users without authentication"""
        response = await client.get("/api/users")
        
        assert response.status_code == 401
    
    async def test_get_user_by_id(self, client, auth_headers, test_user):
        """Test getting specific user by ID"""
        response = await client.get(
            f"/api/users/{test_user.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_user.id
        assert data["username"] == test_user.username
    
    async def test_get_nonexistent_user(self, client, auth_headers):
        """Test getting nonexistent user"""
        response = await client.get(
            "/api/users/99999",
            headers=auth_headers
        )
        
        assert response.status_code == 404
    
    async def test_create_user_as_admin(self, client, admin_headers, test_role):
        """Test creating user as admin"""
        response = await client.post(
            "/api/users",
            headers=admin_headers,
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "password123",
                "full_name": "New User",
                "role_ids": [test_role.id]
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "newuser"
        assert data["email"] == "newuser@example.com"
        assert "password" not in data
    
    async def test_create_user_as_regular_user(self, client, auth_headers):
        """Test creating user as non-admin (should fail)"""
        response = await client.post(
            "/api/users",
            headers=auth_headers,
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "password123"
            }
        )
        
        assert response.status_code == 403
    
    async def test_create_user_duplicate_username(self, client, admin_headers, test_user):
        """Test creating user with duplicate username"""
        response = await client.post(
            "/api/users",
            headers=admin_headers,
            json={
                "username": test_user.username,
                "email": "different@example.com",
                "password": "password123"
            }
        )
        
        assert response.status_code == 400
        assert "Username already registered" in response.json()["detail"]
    
    async def test_create_user_duplicate_email(self, client, admin_headers, test_user):
        """Test creating user with duplicate email"""
        response = await client.post(
            "/api/users",
            headers=admin_headers,
            json={
                "username": "differentuser",
                "email": test_user.email,
                "password": "password123"
            }
        )
        
        assert response.status_code == 400
        assert "Email already registered" in response.json()["detail"]
    
    async def test_update_own_user(self, client, auth_headers, test_user):
        """Test updating own user profile"""
        response = await client.put(
            f"/api/users/{test_user.id}",
            headers=auth_headers,
            json={
                "full_name": "Updated Name",
                "email": "updated@example.com"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "Updated Name"
        assert data["email"] == "updated@example.com"
    
    async def test_update_other_user_as_regular(self, client, auth_headers, admin_user):
        """Test updating another user as regular user (should fail)"""
        response = await client.put(
            f"/api/users/{admin_user.id}",
            headers=auth_headers,
            json={"full_name": "Hacked Name"}
        )
        
        assert response.status_code == 403
    
    async def test_update_user_as_admin(self, client, admin_headers, test_user):
        """Test updating any user as admin"""
        response = await client.put(
            f"/api/users/{test_user.id}",
            headers=admin_headers,
            json={"full_name": "Admin Updated Name"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "Admin Updated Name"
    
    async def test_delete_user_as_admin(self, client, admin_headers, test_user):
        """Test deleting user as admin"""
        response = await client.delete(
            f"/api/users/{test_user.id}",
            headers=admin_headers
        )
        
        assert response.status_code == 200
        
        # Verify deletion
        get_response = await client.get(
            f"/api/users/{test_user.id}",
            headers=admin_headers
        )
        assert get_response.status_code == 404
    
    async def test_delete_user_as_regular(self, client, auth_headers, admin_user):
        """Test deleting user as regular user (should fail)"""
        response = await client.delete(
            f"/api/users/{admin_user.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 403
    
    async def test_delete_self_as_admin(self, client, admin_headers, admin_user):
        """Test admin trying to delete themselves (should fail)"""
        response = await client.delete(
            f"/api/users/{admin_user.id}",
            headers=admin_headers
        )
        
        assert response.status_code == 400
        assert "Cannot delete yourself" in response.json()["detail"]
