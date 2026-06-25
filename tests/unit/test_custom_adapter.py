"""测试自定义 API 适配器"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.ai.base import AIMessage, AIResponse, ToolCall, ToolDefinition
from app.ai.custom import CustomAPIAdapter


@pytest.fixture
def custom_adapter():
    """创建自定义 API 适配器实例"""
    return CustomAPIAdapter(
        api_key="test_key",
        model="custom-model",
        base_url="http://localhost:8080/v1",
    )


def test_custom_adapter_init(custom_adapter):
    """测试适配器初始化"""
    assert custom_adapter.api_key == "test_key"
    assert custom_adapter.model == "custom-model"
    assert custom_adapter.base_url == "http://localhost:8080/v1"


@pytest.mark.asyncio
async def test_custom_adapter_chat_text(custom_adapter):
    """测试文本聊天"""

    # 模拟响应
    mock_choice = MagicMock()
    mock_choice.message.content = "测试回答"
    mock_choice.message.tool_calls = None

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_response.usage = MagicMock(
        prompt_tokens=10,
        completion_tokens=5,
        total_tokens=15,
    )

    with patch.object(
        custom_adapter.client.chat.completions, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.return_value = mock_response

        messages = [AIMessage(role="user", content="你好")]
        response = await custom_adapter.chat(messages)

        assert response.content == "测试回答"
        assert response.tool_calls is None
        assert response.usage["prompt_tokens"] == 10


@pytest.mark.asyncio
async def test_custom_adapter_chat_with_tools(custom_adapter):
    """测试带工具的聊天"""

    # 模拟工具调用响应
    mock_tool_call = MagicMock()
    mock_tool_call.id = "call_001"
    mock_tool_call.function.name = "search"
    mock_tool_call.function.arguments = '{"query": "test"}'

    mock_choice = MagicMock()
    mock_choice.message.content = None
    mock_choice.message.tool_calls = [mock_tool_call]

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_response.usage = None

    with patch.object(
        custom_adapter.client.chat.completions, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.return_value = mock_response

        messages = [AIMessage(role="user", content="搜索")]
        tools = [
            ToolDefinition(
                name="search",
                description="搜索工具",
                parameters={"type": "object", "properties": {}},
            )
        ]
        response = await custom_adapter.chat(messages, tools=tools)

        assert response.content is None
        assert len(response.tool_calls) == 1
        assert response.tool_calls[0].name == "search"


@pytest.mark.asyncio
async def test_custom_adapter_validate_success(custom_adapter):
    """测试验证成功"""

    mock_response = MagicMock()

    with patch.object(
        custom_adapter.client.chat.completions, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.return_value = mock_response

        result = await custom_adapter.validate()
        assert result is True


@pytest.mark.asyncio
async def test_custom_adapter_validate_failure(custom_adapter):
    """测试验证失败"""

    with patch.object(
        custom_adapter.client.chat.completions, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.side_effect = Exception("Connection Error")

        result = await custom_adapter.validate()
        assert result is False


def test_custom_adapter_convert_tools(custom_adapter):
    """测试工具格式转换"""
    tools = [
        ToolDefinition(
            name="test_tool",
            description="测试工具",
            parameters={"type": "object", "properties": {}},
        )
    ]

    converted = custom_adapter._convert_tools(tools)
    assert len(converted) == 1
    assert converted[0]["type"] == "function"
    assert converted[0]["function"]["name"] == "test_tool"
