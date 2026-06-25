"""测试 AI 适配器基类"""

import pytest
from typing import List, Optional

from app.ai.base import (
    AIMessage,
    AIResponse,
    BaseAIAdapter,
    ToolCall,
    ToolDefinition,
)


def test_ai_message():
    """测试 AI 消息"""
    msg = AIMessage(role="user", content="测试问题")
    assert msg.role == "user"
    assert msg.content == "测试问题"
    assert msg.name is None


def test_ai_message_with_name():
    """测试带名称的 AI 消息"""
    msg = AIMessage(role="tool", content="工具结果", name="legal_database")
    assert msg.name == "legal_database"


def test_tool_definition():
    """测试工具定义"""
    tool = ToolDefinition(
        name="legal_database",
        description="查询法律数据库",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "查询关键词"}
            },
            "required": ["query"],
        },
    )
    assert tool.name == "legal_database"
    assert "query" in tool.parameters["properties"]


def test_tool_call():
    """测试工具调用"""
    call = ToolCall(
        id="call_001",
        name="legal_database",
        arguments='{"query": "违约金"}',
    )
    assert call.id == "call_001"
    assert call.name == "legal_database"


def test_ai_response_text():
    """测试文本响应"""
    response = AIResponse(content="测试回答")
    assert response.content == "测试回答"
    assert response.tool_calls is None


def test_ai_response_tool_calls():
    """测试工具调用响应"""
    tool_calls = [
        ToolCall(id="call_001", name="legal_database", arguments='{"query": "test"}'),
    ]
    response = AIResponse(content=None, tool_calls=tool_calls)
    assert response.content is None
    assert len(response.tool_calls) == 1


def test_ai_response_with_usage():
    """测试带使用量的响应"""
    response = AIResponse(
        content="回答",
        usage={"prompt_tokens": 100, "completion_tokens": 50},
    )
    assert response.usage["prompt_tokens"] == 100


def test_base_adapter_is_abstract():
    """测试基类是抽象的"""
    with pytest.raises(TypeError):
        BaseAIAdapter(api_key="test", model="test")


def test_concrete_adapter():
    """测试具体适配器"""

    class TestAdapter(BaseAIAdapter):
        async def chat(
            self,
            messages: List[AIMessage],
            tools: Optional[List[ToolDefinition]] = None,
            temperature: float = 0.7,
            max_tokens: int = 2000,
        ) -> AIResponse:
            return AIResponse(content="测试回答")

        async def validate(self) -> bool:
            return True

    adapter = TestAdapter(api_key="test_key", model="test_model")
    assert adapter.api_key == "test_key"
    assert adapter.model == "test_model"


@pytest.mark.asyncio
async def test_adapter_chat():
    """测试适配器聊天"""

    class TestAdapter(BaseAIAdapter):
        async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000):
            return AIResponse(content="测试回答")

        async def validate(self):
            return True

    adapter = TestAdapter(api_key="test", model="test")
    messages = [AIMessage(role="user", content="你好")]
    response = await adapter.chat(messages)

    assert response.content == "测试回答"


def test_convert_tools():
    """测试工具格式转换"""

    class TestAdapter(BaseAIAdapter):
        async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000):
            pass

        async def validate(self):
            return True

    adapter = TestAdapter(api_key="test", model="test")
    tools = [
        ToolDefinition(
            name="test_tool",
            description="测试工具",
            parameters={"type": "object", "properties": {}},
        )
    ]

    converted = adapter._convert_tools(tools)
    assert len(converted) == 1
    assert converted[0]["type"] == "function"
    assert converted[0]["function"]["name"] == "test_tool"
