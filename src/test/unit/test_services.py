"""Unit tests for service layer"""
import pytest
from src.service.role_service import RoleService
from src.service.user_service import UserService
from src.model.user import RoleCreate, RoleUpdate, UserCreate, UserUpdate
from src.data.models.user import Role, User


@pytest.mark.asyncio
class TestRoleService:
    """Test RoleService"""
    
    async def test_create_role(self, test_session):
        """Test creating a role"""
        service = RoleService(test_session)
        role_data = RoleCreate(
            name="manager",
            description="Manager Role",
            is_active=True
        )
        
        role = await service.create_role(role_data)
        
        assert role.id is not None
        assert role.name == "manager"
        assert role.description == "Manager Role"
        assert role.is_active is True
    
    async def test_get_role_by_id(self, test_session, test_role):
        """Test getting role by ID"""
        service = RoleService(test_session)
        
        role = await service.get_role_by_id(test_role.id)
        
        assert role is not None
        assert role.id == test_role.id
        assert role.name == test_role.name
    
    async def test_get_role_by_name(self, test_session, test_role):
        """Test getting role by name"""
        service = RoleService(test_session)
        
        role = await service.get_role_by_name(test_role.name)
        
        assert role is not None
        assert role.name == test_role.name
    
    async def test_get_all_roles(self, test_session, test_role, admin_role):
        """Test getting all roles"""
        service = RoleService(test_session)
        
        roles = await service.get_all_roles()
        
        assert len(roles) >= 2
        assert any(r.name == "test_role" for r in roles)
        assert any(r.name == "admin" for r in roles)
    
    async def test_update_role(self, test_session, test_role):
        """Test updating a role"""
        service = RoleService(test_session)
        update_data = RoleUpdate(
            description="Updated Description",
            is_active=False
        )
        
        updated_role = await service.update_role(test_role.id, update_data)
        
        assert updated_role is not None
        assert updated_role.description == "Updated Description"
        assert updated_role.is_active is False
    
    async def test_delete_role(self, test_session, test_role):
        """Test deleting a role"""
        service = RoleService(test_session)
        
        result = await service.delete_role(test_role.id)
        
        assert result is True
        
        # Verify deletion
        deleted_role = await service.get_role_by_id(test_role.id)
        assert deleted_role is None


@pytest.mark.asyncio
class TestUserService:
    """Test UserService"""
    
    async def test_create_user(self, test_session, test_role):
        """Test creating a user"""
        service = UserService(test_session)
        user_data = UserCreate(
            username="newuser",
            email="newuser@example.com",
            password="password123",
            full_name="New User",
            role_ids=[test_role.id]
        )
        
        user = await service.create_user(user_data)
        
        assert user.id is not None
        assert user.username == "newuser"
        assert user.email == "newuser@example.com"
        assert user.hashed_password != "password123"
        assert len(user.roles) == 1
    
    async def test_get_user_by_id(self, test_session, test_user):
        """Test getting user by ID"""
        service = UserService(test_session)
        
        user = await service.get_user_by_id(test_user.id)
        
        assert user is not None
        assert user.id == test_user.id
        assert user.username == test_user.username
    
    async def test_get_user_by_username(self, test_session, test_user):
        """Test getting user by username"""
        service = UserService(test_session)
        
        user = await service.get_user_by_username(test_user.username)
        
        assert user is not None
        assert user.username == test_user.username
    
    async def test_get_user_by_email(self, test_session, test_user):
        """Test getting user by email"""
        service = UserService(test_session)
        
        user = await service.get_user_by_email(test_user.email)
        
        assert user is not None
        assert user.email == test_user.email
    
    async def test_authenticate_user_valid(self, test_session, test_user):
        """Test authenticating with valid credentials"""
        service = UserService(test_session)
        
        user = await service.authenticate_user("testuser", "testpass123")
        
        assert user is not None
        assert user.username == "testuser"
    
    async def test_authenticate_user_invalid_password(self, test_session, test_user):
        """Test authenticating with invalid password"""
        service = UserService(test_session)
        
        user = await service.authenticate_user("testuser", "wrongpassword")
        
        assert user is None
    
    async def test_authenticate_user_nonexistent(self, test_session):
        """Test authenticating nonexistent user"""
        service = UserService(test_session)
        
        user = await service.authenticate_user("nonexistent", "password")
        
        assert user is None
    
    async def test_update_user(self, test_session, test_user):
        """Test updating a user"""
        service = UserService(test_session)
        update_data = UserUpdate(
            full_name="Updated Name",
            email="updated@example.com"
        )
        
        updated_user = await service.update_user(test_user.id, update_data)
        
        assert updated_user is not None
        assert updated_user.full_name == "Updated Name"
        assert updated_user.email == "updated@example.com"
    
    async def test_delete_user(self, test_session, test_user):
        """Test deleting a user"""
        service = UserService(test_session)
        
        result = await service.delete_user(test_user.id)
        
        assert result is True
        
        # Verify deletion
        deleted_user = await service.get_user_by_id(test_user.id)
        assert deleted_user is None
