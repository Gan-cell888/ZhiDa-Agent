"""角色 API 路由"""

from typing import List

from fastapi import APIRouter, HTTPException

from app.models.role import Role, RoleCreate, RoleUpdate
from app.services.role import role_service

router = APIRouter(prefix="/api/roles", tags=["roles"])


@router.get("", response_model=List[Role])
async def list_roles():
    """获取所有角色列表"""
    return role_service.list_roles()


@router.get("/{role_id}", response_model=Role)
async def get_role(role_id: str):
    """获取单个角色"""
    role = role_service.get_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    return role


@router.post("", response_model=Role, status_code=201)
async def create_role(role_create: RoleCreate):
    """创建角色"""
    return role_service.create_role(role_create)


@router.put("/{role_id}", response_model=Role)
async def update_role(role_id: str, role_update: RoleUpdate):
    """更新角色"""
    role = role_service.update_role(role_id, role_update)
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    return role


@router.delete("/{role_id}", status_code=204)
async def delete_role(role_id: str):
    """删除角色"""
    result = role_service.delete_role(role_id)
    if not result:
        raise HTTPException(status_code=404, detail="角色不存在")
    return None
