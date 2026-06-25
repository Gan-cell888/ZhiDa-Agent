"""端到端测试 - 完整用户流程"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient

from app.ai.base import AIMessage, AIResponse, BaseAIAdapter
from app.main import app
from app.services import decision as decision_module
from app.services.conversation import conversation_service
from app.services.decision import DecisionEngine
from app.services.role import role_service


class MockAIAdapter(BaseAIAdapter):
    """模拟 AI 适配器"""

    def __init__(self):
        super().__init__("test_key", "test_model")
        self.call_count = 0

    async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000):
        self.call_count += 1
        # 根据消息内容返回不同响应
        last_message = messages[-1].content if messages else ""
        if "违约金" in last_message:
            return AIResponse(content="关于违约金的法律咨询...")
        elif "劳动" in last_message:
            return AIResponse(content="关于劳动合同的法律咨询...")
        else:
            return AIResponse(content="您好，我是法律顾问，有什么可以帮助您的吗？")

    async def validate(self):
        return True


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture(autouse=True)
async def setup():
    """测试前设置"""
    # 初始化数据库
    await conversation_service.init_db()

    # 清理角色数据
    for role in role_service.list_roles():
        role_service.delete_role(role.id)

    # 初始化决策引擎
    decision_module.decision_engine = DecisionEngine(MockAIAdapter())

    yield

    # 清理
    for role in role_service.list_roles():
        role_service.delete_role(role.id)


def test_complete_user_flow(client):
    """测试完整的用户流程

    流程：
    1. 创建角色
    2. 开始新对话
    3. 发送多条消息
    4. 查看对话历史
    5. 继续对话
    """
    # 1. 创建角色
    role_data = {
        "name": "法律顾问",
        "description": "专业法律咨询专家",
        "system_prompt": "你是一位专业的法律顾问，擅长合同法和劳动法。",
        "tools": ["legal_database"],
    }
    role_response = client.post("/api/roles", json=role_data)
    assert role_response.status_code == 201
    role_id = role_response.json()["id"]

    # 2. 开始新对话
    chat_data = {
        "role_id": role_id,
        "message": "你好，我想咨询一下关于合同违约金的问题。",
    }
    chat_response1 = client.post("/api/chat", json=chat_data)
    assert chat_response1.status_code == 200
    conversation_id = chat_response1.json()["conversation_id"]
    assert chat_response1.json()["answer"] is not None

    # 3. 发送第二条消息
    chat_data = {
        "role_id": role_id,
        "message": "违约金的上限是多少？",
        "conversation_id": conversation_id,
    }
    chat_response2 = client.post("/api/chat", json=chat_data)
    assert chat_response2.status_code == 200
    assert chat_response2.json()["conversation_id"] == conversation_id

    # 4. 查看对话历史
    conversations_response = client.get("/api/conversations")
    assert conversations_response.status_code == 200
    assert len(conversations_response.json()) >= 1

    # 5. 查看对话详情
    conv_detail_response = client.get(f"/api/conversations/{conversation_id}")
    assert conv_detail_response.status_code == 200
    assert len(conv_detail_response.json()["messages"]) >= 4  # 2 user + 2 assistant


def test_multiple_roles_flow(client):
    """测试多角色流程

    流程：
    1. 创建多个角色
    2. 使用不同角色进行对话
    3. 验证角色隔离
    """
    # 1. 创建角色
    role1_data = {
        "name": "合同法专家",
        "system_prompt": "你是合同法专家。",
        "tools": ["legal_database"],
    }
    role2_data = {
        "name": "劳动法专家",
        "system_prompt": "你是劳动法专家。",
        "tools": ["legal_database"],
    }

    role1_response = client.post("/api/roles", json=role1_data)
    role2_response = client.post("/api/roles", json=role2_data)

    role1_id = role1_response.json()["id"]
    role2_id = role2_response.json()["id"]

    # 2. 使用角色1对话
    chat1_response = client.post("/api/chat", json={
        "role_id": role1_id,
        "message": "关于合同违约金的问题",
    })
    assert chat1_response.status_code == 200
    conv1_id = chat1_response.json()["conversation_id"]

    # 3. 使用角色2对话
    chat2_response = client.post("/api/chat", json={
        "role_id": role2_id,
        "message": "关于劳动合同解除的问题",
    })
    assert chat2_response.status_code == 200
    conv2_id = chat2_response.json()["conversation_id"]

    # 4. 验证对话隔离
    assert conv1_id != conv2_id

    # 5. 查看对话详情
    conv1_detail = client.get(f"/api/conversations/{conv1_id}").json()
    conv2_detail = client.get(f"/api/conversations/{conv2_id}").json()

    assert conv1_detail["role_id"] == role1_id
    assert conv2_detail["role_id"] == role2_id


def test_role_management_flow(client):
    """测试角色管理流程

    流程：
    1. 创建角色
    2. 更新角色
    3. 查看角色列表
    4. 删除角色
    """
    # 1. 创建角色
    role_data = {
        "name": "法律顾问",
        "system_prompt": "你是法律顾问。",
    }
    create_response = client.post("/api/roles", json=role_data)
    assert create_response.status_code == 201
    role_id = create_response.json()["id"]

    # 2. 更新角色
    update_data = {
        "name": "资深法律顾问",
        "description": "具有20年经验的法律顾问",
    }
    update_response = client.put(f"/api/roles/{role_id}", json=update_data)
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "资深法律顾问"

    # 3. 查看角色列表
    list_response = client.get("/api/roles")
    assert list_response.status_code == 200
    assert len(list_response.json()) >= 1

    # 4. 删除角色
    delete_response = client.delete(f"/api/roles/{role_id}")
    assert delete_response.status_code == 204

    # 5. 验证删除
    get_response = client.get(f"/api/roles/{role_id}")
    assert get_response.status_code == 404


def test_conversation_management_flow(client):
    """测试对话管理流程

    流程：
    1. 创建角色
    2. 创建多个对话
    3. 查看对话列表
    4. 删除对话
    """
    # 1. 创建角色
    role_data = {
        "name": "法律顾问",
        "system_prompt": "你是法律顾问。",
    }
    role_response = client.post("/api/roles", json=role_data)
    role_id = role_response.json()["id"]

    # 2. 创建多个对话
    conv1_response = client.post("/api/chat", json={
        "role_id": role_id,
        "message": "问题1",
    })
    conv2_response = client.post("/api/chat", json={
        "role_id": role_id,
        "message": "问题2",
    })

    conv1_id = conv1_response.json()["conversation_id"]
    conv2_id = conv2_response.json()["conversation_id"]

    # 3. 查看对话列表
    list_response = client.get("/api/conversations")
    assert list_response.status_code == 200
    assert len(list_response.json()) >= 2

    # 4. 删除对话
    delete_response = client.delete(f"/api/conversations/{conv1_id}")
    assert delete_response.status_code == 204

    # 5. 验证删除
    get_response = client.get(f"/api/conversations/{conv1_id}")
    assert get_response.status_code == 404

    # 6. 另一个对话仍然存在
    get_response2 = client.get(f"/api/conversations/{conv2_id}")
    assert get_response2.status_code == 200


def test_error_handling_flow(client):
    """测试错误处理流程

    测试各种错误场景的处理
    """
    # 1. 使用不存在的角色
    chat_response = client.post("/api/chat", json={
        "role_id": "nonexistent",
        "message": "测试",
    })
    assert chat_response.status_code == 404

    # 2. 获取不存在的角色
    get_response = client.get("/api/roles/nonexistent")
    assert get_response.status_code == 404

    # 3. 更新不存在的角色
    update_response = client.put("/api/roles/nonexistent", json={"name": "新名称"})
    assert update_response.status_code == 404

    # 4. 删除不存在的角色
    delete_response = client.delete("/api/roles/nonexistent")
    assert delete_response.status_code == 404

    # 5. 获取不存在的对话
    get_conv_response = client.get("/api/conversations/nonexistent")
    assert get_conv_response.status_code == 404

    # 6. 删除不存在的对话
    delete_conv_response = client.delete("/api/conversations/nonexistent")
    assert delete_conv_response.status_code == 404


def test_api_info(client):
    """测试 API 信息"""
    response = client.get("/api/info")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data
    assert data["name"] == "ZhiDa-Agent"


def test_health_check(client):
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
