"""测试角色 API"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.role import role_service


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture(autouse=True)
def cleanup_roles():
    """清理角色数据"""
    # 测试前清理
    for role in role_service.list_roles():
        role_service.delete_role(role.id)
    yield
    # 测试后清理
    for role in role_service.list_roles():
        role_service.delete_role(role.id)


def test_list_roles_empty(client):
    """测试获取空角色列表"""
    response = client.get("/api/roles")

    assert response.status_code == 200
    assert response.json() == []


def test_create_role(client):
    """测试创建角色"""
    role_data = {
        "name": "法律顾问",
        "description": "专业法律咨询专家",
        "system_prompt": "你是一位专业的法律顾问",
    }
    response = client.post("/api/roles", json=role_data)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "法律顾问"
    assert data["description"] == "专业法律咨询专家"
    assert "id" in data
    assert "created_at" in data


def test_create_role_minimal(client):
    """测试创建角色（最少参数）"""
    role_data = {
        "name": "测试角色",
        "system_prompt": "测试提示词",
    }
    response = client.post("/api/roles", json=role_data)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "测试角色"
    assert data["tools"] == []
    assert data["model"] == "openai/gpt-4"


def test_get_role(client):
    """测试获取单个角色"""
    # 先创建角色
    role_data = {
        "name": "法律顾问",
        "system_prompt": "测试提示词",
    }
    create_response = client.post("/api/roles", json=role_data)
    role_id = create_response.json()["id"]

    # 获取角色
    response = client.get(f"/api/roles/{role_id}")

    assert response.status_code == 200
    assert response.json()["id"] == role_id
    assert response.json()["name"] == "法律顾问"


def test_get_role_not_found(client):
    """测试获取不存在的角色"""
    response = client.get("/api/roles/nonexistent")

    assert response.status_code == 404
    assert "角色不存在" in response.json()["detail"]


def test_list_roles(client):
    """测试获取角色列表"""
    # 创建两个角色
    client.post("/api/roles", json={"name": "角色1", "system_prompt": "提示词1"})
    client.post("/api/roles", json={"name": "角色2", "system_prompt": "提示词2"})

    response = client.get("/api/roles")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_update_role(client):
    """测试更新角色"""
    # 先创建角色
    create_response = client.post(
        "/api/roles",
        json={"name": "原名称", "system_prompt": "提示词"},
    )
    role_id = create_response.json()["id"]

    # 更新角色
    update_data = {"name": "新名称"}
    response = client.put(f"/api/roles/{role_id}", json=update_data)

    assert response.status_code == 200
    assert response.json()["name"] == "新名称"


def test_update_role_not_found(client):
    """测试更新不存在的角色"""
    response = client.put(
        "/api/roles/nonexistent",
        json={"name": "新名称"},
    )

    assert response.status_code == 404


def test_delete_role(client):
    """测试删除角色"""
    # 先创建角色
    create_response = client.post(
        "/api/roles",
        json={"name": "待删除", "system_prompt": "提示词"},
    )
    role_id = create_response.json()["id"]

    # 删除角色
    response = client.delete(f"/api/roles/{role_id}")

    assert response.status_code == 204

    # 验证已删除
    get_response = client.get(f"/api/roles/{role_id}")
    assert get_response.status_code == 404


def test_delete_role_not_found(client):
    """测试删除不存在的角色"""
    response = client.delete("/api/roles/nonexistent")

    assert response.status_code == 404


def test_create_role_validation_error(client):
    """测试创建角色验证错误"""
    # 缺少必需字段
    role_data = {
        "name": "测试角色",
    }
    response = client.post("/api/roles", json=role_data)

    assert response.status_code == 422  # Unprocessable Entity
