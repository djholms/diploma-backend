"""Role management router"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from src.model.user import RoleCreate, RoleUpdate, RoleResponse
from src.model.common import ResponseModel
from src.service.role_service import RoleService
from src.web.dependencies import get_role_service, get_current_superuser
from src.data.models.user import User


router = APIRouter(prefix="/roles", tags=["Roles"])


@router.get("", response_model=List[RoleResponse])
async def get_roles(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    active_only: bool = Query(False),
    role_service: RoleService = Depends(get_role_service),
    current_user: User = Depends(get_current_superuser)
):
    """Get all roles (admin only)"""
    roles = await role_service.get_all_roles(skip=skip, limit=limit, active_only=active_only)
    return roles


@router.get("/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: int,
    role_service: RoleService = Depends(get_role_service),
    current_user: User = Depends(get_current_superuser)
):
    """Get role by ID (admin only)"""
    role = await role_service.get_role_by_id(role_id)
    
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found"
        )
    
    return role


@router.post("", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    role_data: RoleCreate,
    role_service: RoleService = Depends(get_role_service),
    current_user: User = Depends(get_current_superuser)
):
    """Create a new role (admin only)"""
    # Check if role name already exists
    existing_role = await role_service.get_role_by_name(role_data.name)
    if existing_role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role with this name already exists"
        )
    
    role = await role_service.create_role(role_data)
    return role


@router.put("/{role_id}", response_model=RoleResponse)
async def update_role(
    role_id: int,
    role_data: RoleUpdate,
    role_service: RoleService = Depends(get_role_service),
    current_user: User = Depends(get_current_superuser)
):
    """Update role (admin only)"""
    # Check name uniqueness if updating
    if role_data.name:
        existing_role = await role_service.get_role_by_name(role_data.name)
        if existing_role and existing_role.id != role_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Role name already taken"
            )
    
    role = await role_service.update_role(role_id, role_data)
    
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found"
        )
    
    return role


@router.delete("/{role_id}", response_model=ResponseModel[None])
async def delete_role(
    role_id: int,
    role_service: RoleService = Depends(get_role_service),
    current_user: User = Depends(get_current_superuser)
):
    """Delete role (admin only)"""
    success = await role_service.delete_role(role_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found"
        )
    
    return ResponseModel(success=True, message="Role deleted successfully")
