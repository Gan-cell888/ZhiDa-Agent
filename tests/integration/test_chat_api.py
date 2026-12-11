"""测试对话 API"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from app.ai.base import AIMessage, AIResponse, BaseAIAdapter
from app.main import app
from app.services.conversation import conversation_service
from app.services.decision import DecisionEngine, decision_engine, init_decision_engine
from app.services.role import role_service


class MockAIAdapter(BaseAIAdapter):
    """模拟 AI 适配器"""

    def __init__(self):
        super().__init__("test_key", "test_model")

    async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000):
        return AIResponse(content="测试回答")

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
    import app.services.decision as decision_module
    decision_module.decision_engine = DecisionEngine(MockAIAdapter())

    yield

    # 清理
    for role in role_service.list_roles():
        role_service.delete_role(role.id)


@pytest.fixture
def sample_role(client):
    """创建示例角色"""
    role_data = {
        "name": "法律顾问",
        "system_prompt": "你是一位专业的法律顾问",
        "tools": ["legal_database"],
    }
    response = client.post("/api/roles", json=role_data)
    return response.json()


def test_chat_basic(client, sample_role):
    """测试基本聊天"""
    chat_data = {
        "role_id": sample_role["id"],
        "message": "你好",
    }
    response = client.post("/api/chat", json=chat_data)

    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "conversation_id" in data
    assert "tools_used" in data


def test_chat_creates_conversation(client, sample_role):
    """测试聊天创建对话"""
    chat_data = {
        "role_id": sample_role["id"],
        "message": "你好",
    }
    response = client.post("/api/chat", json=chat_data)

    assert response.status_code == 200
    conversation_id = response.json()["conversation_id"]

    # 验证对话存在
    conv_response = client.get(f"/api/conversations/{conversation_id}")
    assert conv_response.status_code == 200


def test_chat_continues_conversation(client, sample_role):
    """测试续接对话"""
    # 第一条消息
    chat_data = {
        "role_id": sample_role["id"],
        "message": "你好",
    }
    response1 = client.post("/api/chat", json=chat_data)
    conversation_id = response1.json()["conversation_id"]

    # 第二条消息
    chat_data = {
        "role_id": sample_role["id"],
        "message": "继续对话",
        "conversation_id": conversation_id,
    }
    response2 = client.post("/api/chat", json=chat_data)

    assert response2.status_code == 200
    assert response2.json()["conversation_id"] == conversation_id


def test_chat_role_not_found(client):
    """测试角色不存在"""
    chat_data = {
        "role_id": "nonexistent",
        "message": "你好",
    }
    response = client.post("/api/chat", json=chat_data)

    assert response.status_code == 404
    assert "角色不存在" in response.json()["detail"]


def test_chat_conversation_not_found(client, sample_role):
    """测试对话不存在"""
    chat_data = {
        "role_id": sample_role["id"],
        "message": "你好",
        "conversation_id": "nonexistent",
    }
    response = client.post("/api/chat", json=chat_data)

    assert response.status_code == 404
    assert "对话不存在" in response.json()["detail"]


def test_list_conversations(client, sample_role):
    """测试获取对话列表"""
    # 创建对话
    client.post(
        "/api/chat",
        json={"role_id": sample_role["id"], "message": "你好"},
    )

    response = client.get("/api/conversations")

    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_get_conversation(client, sample_role):
    """测试获取对话详情"""
    # 创建对话
    chat_response = client.post(
        "/api/chat",
        json={"role_id": sample_role["id"], "message": "你好"},
    )
    conversation_id = chat_response.json()["conversation_id"]

    # 获取对话
    response = client.get(f"/api/conversations/{conversation_id}")

    assert response.status_code == 200
    assert response.json()["id"] == conversation_id


def test_delete_conversation(client, sample_role):
    """测试删除对话"""
    # 创建对话
    chat_response = client.post(
        "/api/chat",
        json={"role_id": sample_role["id"], "message": "你好"},
    )
    conversation_id = chat_response.json()["conversation_id"]

    # 删除对话
    response = client.delete(f"/api/conversations/{conversation_id}")

    assert response.status_code == 204

    # 验证已删除
    get_response = client.get(f"/api/conversations/{conversation_id}")
    assert get_response.status_code == 404


def test_chat_with_tool_calls():
    """测试带工具调用的聊天"""
    # 模拟需要工具的决策
    mock_decision = {
        "need_tool": True,
        "tool_calls": [
            {"name": "legal_database", "arguments": {"query": "违约金"}},
        ],
    }

    with patch("app.services.decision.decision_engine") as mock_engine:
        mock_engine.analyze = AsyncMock(return_value=mock_decision)
        mock_engine.execute_with_tools = AsyncMock(return_value="工具调用结果")

        client = TestClient(app)

        # 创建角色
        role_data = {
            "name": "法律顾问",
            "system_prompt": "你是法律顾问",
            "tools": ["legal_database"],
        }
        role_response = client.post("/api/roles", json=role_data)
        role_id = role_response.json()["id"]

        # 聊天
        chat_data = {
            "role_id": role_id,
            "message": "查询违约金",
        }
        response = client.post("/api/chat", json=chat_data)

        assert response.status_code == 200
        assert "legal_database" in response.json()["tools_used"]


def test_chat_passes_history_to_model(client, sample_role):
    """多轮对话时历史消息被传入模型"""
    import app.services.decision as decision_module

    class RecordingAIAdapter(MockAIAdapter):
        def __init__(self):
            super().__init__()
            self.captured = []

        async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000):
            self.captured.append(list(messages))
            return await super().chat(messages, tools, temperature, max_tokens)

    adapter = RecordingAIAdapter()
    decision_module.decision_engine = DecisionEngine(adapter)

    r1 = client.post(
        "/api/chat",
        json={"role_id": sample_role["id"], "message": "第一个问题"},
    )
    assert r1.status_code == 200

    r2 = client.post(
        "/api/chat",
        json={
            "role_id": sample_role["id"],
            "message": "第二个问题",
            "conversation_id": r1.json()["conversation_id"],
        },
    )
    assert r2.status_code == 200

    # 第二次调用的输入应包含第一条消息（历史上下文）
    contents = [m.content for m in adapter.captured[-1]]
    assert "第一个问题" in contents
    assert contents[-1] == "第二个问题"


def test_regenerate_message(client, sample_role):
    """重新生成不重复写入用户消息"""
    r = client.post(
        "/api/chat",
        json={"role_id": sample_role["id"], "message": "你好"},
    )
    assert r.status_code == 200
    conv_id = r.json()["conversation_id"]

    r2 = client.post(
        "/api/chat",
        json={
            "role_id": sample_role["id"],
            "message": "你好",
            "conversation_id": conv_id,
            "regenerate": True,
        },
    )
    assert r2.status_code == 200
    assert r2.json()["message_id"]

    conv = client.get(f"/api/conversations/{conv_id}").json()
    user_msgs = [m for m in conv["messages"] if m["role"] == "user"]
    # 用户消息未重复写入，仍是 1 条用户 + 1 条助手
    assert len(user_msgs) == 1
    assert len(conv["messages"]) == 2


def test_delete_message_endpoint(client, sample_role):
    """删除消息 API 同步删除数据库记录"""
    r = client.post(
        "/api/chat",
        json={"role_id": sample_role["id"], "message": "你好"},
    )
    conv_id = r.json()["conversation_id"]
    conv = client.get(f"/api/conversations/{conv_id}").json()
    msg_id = conv["messages"][0]["id"]

    resp = client.delete(f"/api/conversations/{conv_id}/messages/{msg_id}")
    assert resp.status_code == 204

    conv2 = client.get(f"/api/conversations/{conv_id}").json()
    assert len(conv2["messages"]) == 1

    # 重复删除返回 404
    resp2 = client.delete(f"/api/conversations/{conv_id}/messages/{msg_id}")
    assert resp2.status_code == 404


def test_chat_regenerate_without_user_message(client, sample_role):
    """空对话重新生成返回 400"""
    r = client.post(
        "/api/chat",
        json={"role_id": sample_role["id"], "message": "你好"},
    )
    conv_id = r.json()["conversation_id"]
    conv = client.get(f"/api/conversations/{conv_id}").json()
    # 删除全部消息后再重新生成
    for m in conv["messages"]:
        client.delete(f"/api/conversations/{conv_id}/messages/{m['id']}")

    resp = client.post(
        "/api/chat",
        json={
            "role_id": sample_role["id"],
            "message": "你好",
            "conversation_id": conv_id,
            "regenerate": True,
        },
    )
    assert resp.status_code == 400
