"""测试 OpenAI 适配器"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.ai.base import AIMessage, AIResponse, ToolCall, ToolDefinition
from app.ai.openai import OpenAIAdapter


@pytest.fixture
def openai_adapter():
    """创建 OpenAI 适配器实例"""
    return OpenAIAdapter(
        api_key="test_key",
        model="gpt-4",
        base_url="https://api.openai.com/v1",
    )


def test_openai_adapter_init(openai_adapter):
    """测试适配器初始化"""
    assert openai_adapter.api_key == "test_key"
    assert openai_adapter.model == "gpt-4"
    assert openai_adapter.base_url == "https://api.openai.com/v1"


@pytest.mark.asyncio
async def test_openai_adapter_chat_text(openai_adapter):
    """测试文本聊天"""

    # 模拟 OpenAI 响应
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
        openai_adapter.client.chat.completions, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.return_value = mock_response

        messages = [AIMessage(role="user", content="你好")]
        response = await openai_adapter.chat(messages)

        assert response.content == "测试回答"
        assert response.tool_calls is None
        assert response.usage["prompt_tokens"] == 10


@pytest.mark.asyncio
async def test_openai_adapter_chat_with_tools(openai_adapter):
    """测试带工具的聊天"""

    # 模拟工具调用响应
    mock_tool_call = MagicMock()
    mock_tool_call.id = "call_001"
    mock_tool_call.function.name = "legal_database"
    mock_tool_call.function.arguments = '{"query": "违约金"}'

    mock_choice = MagicMock()
    mock_choice.message.content = None
    mock_choice.message.tool_calls = [mock_tool_call]

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_response.usage = None

    with patch.object(
        openai_adapter.client.chat.completions, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.return_value = mock_response

        messages = [AIMessage(role="user", content="查询违约金")]
        tools = [
            ToolDefinition(
                name="legal_database",
                description="查询法律数据库",
                parameters={"type": "object", "properties": {}},
            )
        ]
        response = await openai_adapter.chat(messages, tools=tools)

        assert response.content is None
        assert len(response.tool_calls) == 1
        assert response.tool_calls[0].name == "legal_database"


@pytest.mark.asyncio
async def test_openai_adapter_validate_success(openai_adapter):
    """测试验证成功"""

    mock_response = MagicMock()

    with patch.object(
        openai_adapter.client.chat.completions, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.return_value = mock_response

        result = await openai_adapter.validate()
        assert result is True


@pytest.mark.asyncio
async def test_openai_adapter_validate_failure(openai_adapter):
    """测试验证失败"""

    with patch.object(
        openai_adapter.client.chat.completions, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.side_effect = Exception("API Error")

        result = await openai_adapter.validate()
        assert result is False


def test_openai_adapter_convert_tools(openai_adapter):
    """测试工具格式转换"""
    tools = [
        ToolDefinition(
            name="test_tool",
            description="测试工具",
            parameters={"type": "object", "properties": {}},
        )
    ]

    converted = openai_adapter._convert_tools(tools)
    assert len(converted) == 1
    assert converted[0]["type"] == "function"
    assert converted[0]["function"]["name"] == "test_tool"
    assert converted[0]["function"]["description"] == "测试工具"
