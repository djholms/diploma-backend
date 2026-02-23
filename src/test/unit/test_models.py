"""Unit tests for Pydantic models"""
import pytest
from pydantic import ValidationError
from datetime import datetime
from src.model.user import (
    RoleCreate,
    RoleUpdate,
    RoleResponse,
    UserCreate,
    UserUpdate,
    UserResponse,
    UserLogin,
    Token
)


class TestRoleSchemas:
    """Test role Pydantic schemas"""
    
    def test_role_create_valid(self):
        """Test valid role creation schema"""
        role = RoleCreate(
            name="test_role",
            description="Test Role Description",
            is_active=True
        )
        
        assert role.name == "test_role"
        assert role.description == "Test Role Description"
        assert role.is_active is True
    
    def test_role_create_minimal(self):
        """Test role creation with minimal data"""
        role = RoleCreate(name="test")
        
        assert role.name == "test"
        assert role.description is None
        assert role.is_active is True
    
    def test_role_create_invalid_name(self):
        """Test role creation with invalid name"""
        with pytest.raises(ValidationError):
            RoleCreate(name="")
    
    def test_role_update(self):
        """Test role update schema"""
        role_update = RoleUpdate(
            name="updated_role",
            is_active=False
        )
        
        assert role_update.name == "updated_role"
        assert role_update.is_active is False
        assert role_update.description is None


class TestUserSchemas:
    """Test user Pydantic schemas"""
    
    def test_user_create_valid(self):
        """Test valid user creation schema"""
        user = UserCreate(
            username="testuser",
            email="test@example.com",
            password="password123",
            full_name="Test User",
            role_ids=[1, 2]
        )
        
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.password == "password123"
        assert user.full_name == "Test User"
        assert user.role_ids == [1, 2]
    
    def test_user_create_minimal(self):
        """Test user creation with minimal data"""
        user = UserCreate(
            username="testuser",
            email="test@example.com",
            password="pass123"
        )
        
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.is_active is True
        assert user.role_ids == []
    
    def test_user_create_invalid_email(self):
        """Test user creation with invalid email"""
        with pytest.raises(ValidationError):
            UserCreate(
                username="testuser",
                email="invalid-email",
                password="pass123"
            )
    
    def test_user_create_short_username(self):
        """Test user creation with short username"""
        with pytest.raises(ValidationError):
            UserCreate(
                username="ab",
                email="test@example.com",
                password="pass123"
            )
    
    def test_user_create_short_password(self):
        """Test user creation with short password"""
        with pytest.raises(ValidationError):
            UserCreate(
                username="testuser",
                email="test@example.com",
                password="123"
            )
    
    def test_user_update(self):
        """Test user update schema"""
        user_update = UserUpdate(
            username="newusername",
            email="new@example.com"
        )
        
        assert user_update.username == "newusername"
        assert user_update.email == "new@example.com"
        assert user_update.password is None
    
    def test_user_login(self):
        """Test user login schema"""
        login = UserLogin(
            username="testuser",
            password="password123"
        )
        
        assert login.username == "testuser"
        assert login.password == "password123"
    
    def test_token_schema(self):
        """Test token schema"""
        token = Token(access_token="fake.jwt.token")
        
        assert token.access_token == "fake.jwt.token"
        assert token.token_type == "bearer"
