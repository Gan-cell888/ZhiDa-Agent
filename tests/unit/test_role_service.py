"""测试角色服务"""

import json
import pytest
from pathlib import Path
from unittest.mock import patch

from app.models.role import RoleCreate, RoleUpdate
from app.services.role import RoleService


@pytest.fixture
def tmp_roles_file(tmp_path):
    """创建临时角色文件"""
    return tmp_path / "roles.json"


@pytest.fixture
def role_service(tmp_roles_file):
    """创建角色服务实例"""
    with patch("app.services.role.settings") as mock_settings:
        mock_settings.ROLES_FILE = tmp_roles_file
        service = RoleService()
    return service


def test_create_role(role_service):
    """测试创建角色"""
    role_create = RoleCreate(
        name="法律顾问",
        description="专业法律咨询专家",
        system_prompt="你是一位专业的法律顾问",
    )
    role = role_service.create_role(role_create)

    assert role.id.startswith("role_")
    assert role.name == "法律顾问"
    assert role.description == "专业法律咨询专家"


def test_list_roles_empty(role_service):
    """测试空角色列表"""
    roles = role_service.list_roles()
    assert roles == []


def test_list_roles(role_service):
    """测试角色列表"""
    # 创建两个角色
    role_service.create_role(
        RoleCreate(name="角色1", system_prompt="提示词1")
    )
    role_service.create_role(
        RoleCreate(name="角色2", system_prompt="提示词2")
    )

    roles = role_service.list_roles()
    assert len(roles) == 2


def test_get_role(role_service):
    """测试获取角色"""
    role_create = RoleCreate(name="法律顾问", system_prompt="提示词")
    created = role_service.create_role(role_create)

    role = role_service.get_role(created.id)
    assert role is not None
    assert role.name == "法律顾问"


def test_get_role_not_found(role_service):
    """测试获取不存在的角色"""
    role = role_service.get_role("nonexistent")
    assert role is None


def test_update_role(role_service):
    """测试更新角色"""
    role_create = RoleCreate(name="法律顾问", system_prompt="提示词")
    created = role_service.create_role(role_create)

    update = RoleUpdate(name="新名称")
    updated = role_service.update_role(created.id, update)

    assert updated is not None
    assert updated.name == "新名称"


def test_update_role_not_found(role_service):
    """测试更新不存在的角色"""
    update = RoleUpdate(name="新名称")
    result = role_service.update_role("nonexistent", update)
    assert result is None


def test_delete_role(role_service):
    """测试删除角色"""
    role_create = RoleCreate(name="法律顾问", system_prompt="提示词")
    created = role_service.create_role(role_create)

    result = role_service.delete_role(created.id)
    assert result is True

    role = role_service.get_role(created.id)
    assert role is None


def test_delete_role_not_found(role_service):
    """测试删除不存在的角色"""
    result = role_service.delete_role("nonexistent")
    assert result is False


def test_persistence(tmp_roles_file):
    """测试持久化"""
    # 创建服务并添加角色
    with patch("app.services.role.settings") as mock_settings:
        mock_settings.ROLES_FILE = tmp_roles_file
        service1 = RoleService()
        service1.create_role(RoleCreate(name="法律顾问", system_prompt="提示词"))

    # 重新加载服务
    with patch("app.services.role.settings") as mock_settings:
        mock_settings.ROLES_FILE = tmp_roles_file
        service2 = RoleService()
        roles = service2.list_roles()

    assert len(roles) == 1
    assert roles[0].name == "法律顾问"
