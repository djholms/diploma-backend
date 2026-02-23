"""End-to-end tests for complete user workflows"""
import pytest


@pytest.mark.asyncio
class TestCompleteUserWorkflow:
    """Test complete user management workflow"""
    
    async def test_complete_user_lifecycle(self, client, admin_headers, test_role):
        """Test complete user lifecycle: create -> read -> update -> delete"""
        
        # Step 1: Create user
        create_response = await client.post(
            "/api/users",
            headers=admin_headers,
            json={
                "username": "lifecycle_user",
                "email": "lifecycle@example.com",
                "password": "password123",
                "full_name": "Lifecycle User",
                "role_ids": [test_role.id]
            }
        )
        assert create_response.status_code == 201
        created_user = create_response.json()
        user_id = created_user["id"]
        
        # Step 2: Login as new user
        login_response = await client.post(
            "/api/auth/login",
            data={"username": "lifecycle_user", "password": "password123"}
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {token}"}
        
        # Step 3: Get current user info
        me_response = await client.get(
            "/api/auth/me",
            headers=user_headers
        )
        assert me_response.status_code == 200
        assert me_response.json()["username"] == "lifecycle_user"
        
        # Step 4: Update user profile
        update_response = await client.put(
            f"/api/users/{user_id}",
            headers=user_headers,
            json={"full_name": "Updated Lifecycle User"}
        )
        assert update_response.status_code == 200
        assert update_response.json()["full_name"] == "Updated Lifecycle User"
        
        # Step 5: Admin deletes user
        delete_response = await client.delete(
            f"/api/users/{user_id}",
            headers=admin_headers
        )
        assert delete_response.status_code == 200
        
        # Step 6: Verify user is deleted
        get_response = await client.get(
            f"/api/users/{user_id}",
            headers=admin_headers
        )
        assert get_response.status_code == 404


@pytest.mark.asyncio
class TestCompleteRoleWorkflow:
    """Test complete role management workflow"""
    
    async def test_complete_role_lifecycle(self, client, admin_headers):
        """Test complete role lifecycle: create -> assign to user -> update -> delete"""
        
        # Step 1: Create role
        create_role_response = await client.post(
            "/api/roles",
            headers=admin_headers,
            json={
                "name": "workflow_role",
                "description": "Workflow Test Role",
                "is_active": True
            }
        )
        assert create_role_response.status_code == 201
        role = create_role_response.json()
        role_id = role["id"]
        
        # Step 2: Create user with this role
        create_user_response = await client.post(
            "/api/users",
            headers=admin_headers,
            json={
                "username": "role_workflow_user",
                "email": "roleuser@example.com",
                "password": "password123",
                "role_ids": [role_id]
            }
        )
        assert create_user_response.status_code == 201
        user = create_user_response.json()
        assert any(r["id"] == role_id for r in user["roles"])
        
        # Step 3: Update role
        update_role_response = await client.put(
            f"/api/roles/{role_id}",
            headers=admin_headers,
            json={"description": "Updated Workflow Role"}
        )
        assert update_role_response.status_code == 200
        assert update_role_response.json()["description"] == "Updated Workflow Role"
        
        # Step 4: Get all roles and verify update
        get_roles_response = await client.get(
            "/api/roles",
            headers=admin_headers
        )
        assert get_roles_response.status_code == 200
        roles = get_roles_response.json()
        workflow_role = next((r for r in roles if r["id"] == role_id), None)
        assert workflow_role is not None
        assert workflow_role["description"] == "Updated Workflow Role"


@pytest.mark.asyncio
class TestAuthenticationFlow:
    """Test authentication flow scenarios"""
    
    async def test_token_expiration_flow(self, client, test_user):
        """Test token generation and usage"""
        
        # Step 1: Login and get token
        login_response = await client.post(
            "/api/auth/login",
            data={"username": "testuser", "password": "testpass123"}
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        # Step 2: Use token for authenticated request
        headers = {"Authorization": f"Bearer {token}"}
        me_response = await client.get("/api/auth/me", headers=headers)
        assert me_response.status_code == 200
        
        # Step 3: Try to access protected resource
        users_response = await client.get("/api/users", headers=headers)
        assert users_response.status_code == 200
    
    async def test_multiple_login_sessions(self, client, test_user):
        """Test multiple simultaneous login sessions"""
        
        # Login multiple times
        tokens = []
        for _ in range(3):
            response = await client.post(
                "/api/auth/login",
                data={"username": "testuser", "password": "testpass123"}
            )
            assert response.status_code == 200
            tokens.append(response.json()["access_token"])
        
        # Verify all tokens work
        for token in tokens:
            headers = {"Authorization": f"Bearer {token}"}
            response = await client.get("/api/auth/me", headers=headers)
            assert response.status_code == 200


@pytest.mark.asyncio
class TestPermissionWorkflow:
    """Test permission and access control workflows"""
    
    async def test_role_based_access_control(self, client, admin_headers, auth_headers):
        """Test RBAC: admin can do everything, regular user has limitations"""
        
        # Admin can create user
        admin_create = await client.post(
            "/api/users",
            headers=admin_headers,
            json={
                "username": "rbac_test_user",
                "email": "rbac@example.com",
                "password": "password123"
            }
        )
        assert admin_create.status_code == 201
        
        # Regular user cannot create user
        user_create = await client.post(
            "/api/users",
            headers=auth_headers,
            json={
                "username": "rbac_test_user2",
                "email": "rbac2@example.com",
                "password": "password123"
            }
        )
        assert user_create.status_code == 403
        
        # Admin can access roles
        admin_roles = await client.get("/api/roles", headers=admin_headers)
        assert admin_roles.status_code == 200
        
        # Regular user cannot access roles
        user_roles = await client.get("/api/roles", headers=auth_headers)
        assert user_roles.status_code == 403


@pytest.mark.asyncio
class TestSystemHealthAndInfo:
    """Test system health and information endpoints"""
    
    async def test_health_check(self, client):
        """Test health check endpoint"""
        response = await client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    async def test_root_endpoint(self, client):
        """Test root endpoint returns system info"""
        response = await client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Spasinnya Food System" in data["message"]
        assert "version" in data
        assert "docs" in data
