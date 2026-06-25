"""测试角色模型"""

import pytest
from pydantic import ValidationError

from app.models.role import Role, RoleConfig, RoleCreate, RoleUpdate


def test_role_config_valid():
    """测试有效的角色配置"""
    config = RoleConfig(
        name="法律顾问",
        description="专业法律咨询专家",
        system_prompt="你是一位专业的法律顾问",
        tools=["legal_database"],
        model="openai/gpt-4",
    )
    assert config.name == "法律顾问"
    assert config.tools == ["legal_database"]


def test_role_config_default_tools():
    """测试默认工具列表"""
    config = RoleConfig(name="测试角色", system_prompt="测试提示词")
    assert config.tools == []
    assert config.model == "openai/gpt-4"


def test_role_config_invalid_name():
    """测试无效的角色名称"""
    with pytest.raises(ValidationError):
        RoleConfig(name="", system_prompt="测试提示词")


def test_role_config_invalid_system_prompt():
    """测试无效的系统提示词"""
    with pytest.raises(ValidationError):
        RoleConfig(name="测试角色", system_prompt="")


def test_role_create():
    """测试创建角色请求"""
    role_create = RoleCreate(
        name="法律顾问",
        system_prompt="你是一位专业的法律顾问",
    )
    assert role_create.name == "法律顾问"
    assert role_create.tools == []


def test_role_update():
    """测试更新角色请求"""
    update = RoleUpdate(name="新名称")
    assert update.name == "新名称"
    assert update.system_prompt is None
    assert update.tools is None


def test_role_update_partial():
    """测试部分更新"""
    update = RoleUpdate(description="新描述")
    assert update.name is None
    assert update.description == "新描述"


def test_role_full():
    """测试完整的角色模型"""
    from datetime import datetime

    role = Role(
        id="role_001",
        name="法律顾问",
        description="专业法律咨询专家",
        system_prompt="你是一位专业的法律顾问",
        tools=["legal_database"],
        model="openai/gpt-4",
        created_at=datetime(2026, 6, 25, 10, 0, 0),
        updated_at=datetime(2026, 6, 25, 10, 0, 0),
    )
    assert role.id == "role_001"
    assert role.name == "法律顾问"
    assert "legal_database" in role.tools


def test_role_to_dict():
    """测试角色转字典"""
    from datetime import datetime

    role = Role(
        id="role_001",
        name="法律顾问",
        system_prompt="测试提示词",
        created_at=datetime(2026, 6, 25, 10, 0, 0),
        updated_at=datetime(2026, 6, 25, 10, 0, 0),
    )
    data = role.model_dump()
    assert data["id"] == "role_001"
    assert data["name"] == "法律顾问"
    assert "created_at" in data
