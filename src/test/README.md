# Testing Guide - Spasinnya Food System

**Version:** 0.1.2  
**Last Updated:** 2026-01-20

## Overview

This document describes the testing strategy and structure for the Spasinnya Food System API.

📚 **Full documentation:** [docs/testing.md](../../docs/testing.md)

## Test Structure

```
src/test/
├── conftest.py           # Shared fixtures and configuration
├── unit/                 # Unit tests
│   ├── test_security.py  # Security utilities tests
│   ├── test_models.py    # Pydantic schema tests
│   └── test_services.py  # Service layer tests
├── integration/          # Integration tests
│   ├── test_auth_api.py  # Authentication endpoints
│   ├── test_user_api.py  # User management endpoints
│   └── test_role_api.py  # Role management endpoints
└── e2e/                  # End-to-end tests
    └── test_workflows.py # Complete user workflows
```

## Test Categories

### 1. Unit Tests (`src/test/unit/`)

Test individual components in isolation:
- **Security**: Password hashing, JWT token generation/validation
- **Models**: Pydantic schema validation
- **Services**: Business logic without HTTP layer

### 2. Integration Tests (`src/test/integration/`)

Test API endpoints with database:
- **Authentication**: Login, token usage, current user
- **Users**: CRUD operations, permissions
- **Roles**: CRUD operations, admin-only access

### 3. End-to-End Tests (`src/test/e2e/`)

Test complete workflows:
- User lifecycle (create → login → update → delete)
- Role assignment and management
- Permission enforcement
- Multi-session scenarios

## Installation

Install test dependencies:

```bash
pip install pytest pytest-asyncio httpx
```

## Running Tests

### Run all tests:
```bash
pytest
```

### Run specific test category:
```bash
# Unit tests only
pytest src/test/unit/

# Integration tests only
pytest src/test/integration/

# E2E tests only
pytest src/test/e2e/
```

### Run specific test file:
```bash
pytest src/test/unit/test_security.py
```

### Run specific test:
```bash
pytest src/test/unit/test_security.py::TestPasswordHashing::test_hash_password
```

### Run with verbose output:
```bash
pytest -v
```

### Run with coverage:
```bash
pytest --cov=src --cov-report=html
```

## Test Fixtures

Common fixtures available in all tests (defined in `conftest.py`):

- `test_session`: Async database session with in-memory SQLite
- `client`: Async HTTP client for API testing
- `test_role`: Pre-created test role
- `admin_role`: Pre-created admin role
- `test_user`: Pre-created regular user
- `admin_user`: Pre-created admin user
- `auth_headers`: Authentication headers for regular user
- `admin_headers`: Authentication headers for admin user

## Example Usage

### Unit Test Example:
```python
def test_hash_password():
    """Test password hashing"""
    password = "test123"
    hashed = get_password_hash(password)
    
    assert hashed is not None
    assert verify_password(password, hashed) is True
```

### Integration Test Example:
```python
@pytest.mark.asyncio
async def test_login_success(client, test_user):
    """Test successful login"""
    response = await client.post(
        "/api/auth/login",
        data={"username": "testuser", "password": "testpass123"}
    )
    
    assert response.status_code == 200
    assert "access_token" in response.json()
```

### E2E Test Example:
```python
@pytest.mark.asyncio
async def test_complete_user_lifecycle(client, admin_headers):
    """Test create -> read -> update -> delete"""
    # Create
    create_response = await client.post(
        "/api/users",
        headers=admin_headers,
        json={...}
    )
    # ... more steps
```

## Best Practices

1. **Use descriptive test names**: Test names should clearly describe what is being tested
2. **One assertion per concept**: Keep tests focused and simple
3. **Use fixtures**: Reuse common setup through pytest fixtures
4. **Clean up**: Tests should not affect each other (handled by fixtures)
5. **Test edge cases**: Include negative tests and boundary conditions
6. **Mock external dependencies**: Use in-memory database for speed

## Coverage Goals

- **Unit tests**: Aim for 90%+ coverage of service layer
- **Integration tests**: Cover all API endpoints
- **E2E tests**: Cover main user workflows

## Continuous Integration

Tests can be run in CI/CD pipeline:

```yaml
# Example GitHub Actions
- name: Run tests
  run: |
    pytest --cov=src --cov-report=xml
    
- name: Upload coverage
  uses: codecov/codecov-action@v3
```

## Test Database

Tests use an in-memory SQLite database that is:
- Created fresh for each test
- Isolated from production data
- Fast and reliable
- Automatically cleaned up

## Troubleshooting

### Tests fail with "database locked":
- This usually means async operations aren't being properly awaited
- Check that all database operations use `await`

### Fixture not found:
- Ensure `conftest.py` is in the correct location
- Check fixture scope matches test scope

### Import errors:
- Verify `sys.path` modifications in conftest.py
- Check that all required packages are installed

## Writing New Tests

When adding new features:

1. Write unit tests for new services/utilities
2. Write integration tests for new API endpoints
3. Update E2E tests if workflow changes
4. Run all tests before committing

Example test template:

```python
import pytest

@pytest.mark.asyncio
class TestNewFeature:
    """Test new feature"""
    
    async def test_feature_success_case(self, client, auth_headers):
        """Test successful feature execution"""
        response = await client.post(
            "/api/feature",
            headers=auth_headers,
            json={"data": "value"}
        )
        
        assert response.status_code == 200
        assert response.json()["result"] == "expected"
    
    async def test_feature_error_case(self, client, auth_headers):
        """Test feature error handling"""
        response = await client.post(
            "/api/feature",
            headers=auth_headers,
            json={"invalid": "data"}
        )
        
        assert response.status_code == 400
```

## Summary

The test suite ensures:
- ✅ Code quality and reliability
- ✅ Regression prevention
- ✅ Documentation of expected behavior
- ✅ Confidence in refactoring
- ✅ API contract validation

Run tests regularly during development and before deployment!
