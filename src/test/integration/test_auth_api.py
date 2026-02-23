"""Integration tests for authentication endpoints"""
import pytest


@pytest.mark.asyncio
class TestAuthenticationEndpoints:
    """Test authentication API endpoints"""
    
    async def test_login_success(self, client, test_user):
        """Test successful login"""
        response = await client.post(
            "/api/auth/login",
            data={"username": "testuser", "password": "testpass123"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 0
    
    async def test_login_invalid_username(self, client, test_user):
        """Test login with invalid username"""
        response = await client.post(
            "/api/auth/login",
            data={"username": "wronguser", "password": "testpass123"}
        )
        
        assert response.status_code == 401
        assert "Incorrect username or password" in response.json()["detail"]
    
    async def test_login_invalid_password(self, client, test_user):
        """Test login with invalid password"""
        response = await client.post(
            "/api/auth/login",
            data={"username": "testuser", "password": "wrongpassword"}
        )
        
        assert response.status_code == 401
        assert "Incorrect username or password" in response.json()["detail"]
    
    async def test_get_current_user(self, client, auth_headers):
        """Test getting current user info"""
        response = await client.get(
            "/api/auth/me",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "testuser"
        assert data["email"] == "test@example.com"
        assert "hashed_password" not in data
    
    async def test_get_current_user_no_token(self, client):
        """Test getting current user without token"""
        response = await client.get("/api/auth/me")
        
        assert response.status_code == 401
    
    async def test_get_current_user_invalid_token(self, client):
        """Test getting current user with invalid token"""
        response = await client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"}
        )
        
        assert response.status_code == 401
