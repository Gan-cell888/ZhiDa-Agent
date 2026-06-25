"""测试 Claude 适配器"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.ai.base import AIMessage, AIResponse, ToolCall, ToolDefinition
from app.ai.claude import ClaudeAdapter


@pytest.fixture
def claude_adapter():
    """创建 Claude 适配器实例"""
    return ClaudeAdapter(
        api_key="test_key",
        model="claude-3-sonnet-20240229",
    )


def test_claude_adapter_init(claude_adapter):
    """测试适配器初始化"""
    assert claude_adapter.api_key == "test_key"
    assert claude_adapter.model == "claude-3-sonnet-20240229"


@pytest.mark.asyncio
async def test_claude_adapter_chat_text(claude_adapter):
    """测试文本聊天"""

    # 模拟 Claude 响应
    mock_text_block = MagicMock()
    mock_text_block.type = "text"
    mock_text_block.text = "测试回答"

    mock_response = MagicMock()
    mock_response.content = [mock_text_block]
    mock_response.usage = MagicMock(
        input_tokens=10,
        output_tokens=5,
    )

    with patch.object(
        claude_adapter.client.messages, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.return_value = mock_response

        messages = [AIMessage(role="user", content="你好")]
        response = await claude_adapter.chat(messages)

        assert response.content == "测试回答"
        assert response.tool_calls is None
        assert response.usage["prompt_tokens"] == 10


@pytest.mark.asyncio
async def test_claude_adapter_chat_with_system(claude_adapter):
    """测试带系统提示的聊天"""

    mock_text_block = MagicMock()
    mock_text_block.type = "text"
    mock_text_block.text = "回答"

    mock_response = MagicMock()
    mock_response.content = [mock_text_block]
    mock_response.usage = None

    with patch.object(
        claude_adapter.client.messages, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.return_value = mock_response

        messages = [
            AIMessage(role="system", content="你是法律顾问"),
            AIMessage(role="user", content="你好"),
        ]
        response = await claude_adapter.chat(messages)

        # 验证系统提示被正确传递
        call_kwargs = mock_create.call_args[1]
        assert call_kwargs["system"] == "你是法律顾问"


@pytest.mark.asyncio
async def test_claude_adapter_chat_with_tools(claude_adapter):
    """测试带工具的聊天"""

    mock_tool_block = MagicMock()
    mock_tool_block.type = "tool_use"
    mock_tool_block.id = "call_001"
    mock_tool_block.name = "legal_database"
    mock_tool_block.input = {"query": "违约金"}

    mock_response = MagicMock()
    mock_response.content = [mock_tool_block]
    mock_response.usage = None

    with patch.object(
        claude_adapter.client.messages, "create", new_callable=AsyncMock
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
        response = await claude_adapter.chat(messages, tools=tools)

        assert response.content is None
        assert len(response.tool_calls) == 1
        assert response.tool_calls[0].name == "legal_database"


@pytest.mark.asyncio
async def test_claude_adapter_validate_success(claude_adapter):
    """测试验证成功"""

    mock_response = MagicMock()

    with patch.object(
        claude_adapter.client.messages, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.return_value = mock_response

        result = await claude_adapter.validate()
        assert result is True


@pytest.mark.asyncio
async def test_claude_adapter_validate_failure(claude_adapter):
    """测试验证失败"""

    with patch.object(
        claude_adapter.client.messages, "create", new_callable=AsyncMock
    ) as mock_create:
        mock_create.side_effect = Exception("API Error")

        result = await claude_adapter.validate()
        assert result is False


def test_claude_adapter_convert_tools(claude_adapter):
    """测试工具格式转换"""
    tools = [
        ToolDefinition(
            name="test_tool",
            description="测试工具",
            parameters={"type": "object", "properties": {}},
        )
    ]

    converted = claude_adapter._convert_claude_tools(tools)
    assert len(converted) == 1
    assert converted[0]["name"] == "test_tool"
    assert converted[0]["description"] == "测试工具"
    assert "input_schema" in converted[0]
