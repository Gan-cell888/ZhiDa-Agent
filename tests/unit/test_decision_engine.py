"""测试决策引擎"""

import pytest
from typing import List, Optional
from unittest.mock import AsyncMock, MagicMock, patch

from app.ai.base import AIMessage, AIResponse, BaseAIAdapter, ToolDefinition
from app.services.decision import DecisionEngine, init_decision_engine
from app.services.tool_manager import tool_manager
from app.tools.base import BaseTool, ToolParameter, ToolResult


class MockAIAdapter(BaseAIAdapter):
    """模拟 AI 适配器"""

    def __init__(self, response: str = '{"need_tool": false, "answer": "测试回答"}'):
        super().__init__("test_key", "test_model")
        self.response = response

    async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000):
        return AIResponse(content=self.response)

    async def validate(self):
        return True


class MockTool(BaseTool):
    """模拟工具"""

    name = "mock_tool"
    description = "模拟工具"
    parameters = [
        ToolParameter(
            name="query",
            type="string",
            description="查询",
            required=True,
        )
    ]

    async def execute(self, **kwargs) -> ToolResult:
        return ToolResult(success=True, data={"result": "mock_result"})


@pytest.fixture
def mock_ai_adapter():
    """创建模拟 AI 适配器"""
    return MockAIAdapter()


@pytest.fixture
def decision_engine(mock_ai_adapter):
    """创建决策引擎实例"""
    return DecisionEngine(mock_ai_adapter)


@pytest.fixture
def tool_manager_with_mock():
    """创建带模拟工具的管理器"""
    tool_manager.register(MockTool())
    yield tool_manager
    tool_manager.unregister("mock_tool")


def test_decision_engine_init(decision_engine):
    """测试决策引擎初始化"""
    assert decision_engine.ai_adapter is not None


@pytest.mark.asyncio
async def test_analyze_no_tool_needed(decision_engine):
    """测试分析 - 不需要工具"""
    result = await decision_engine.analyze("你好")

    assert result["need_tool"] is False
    assert "answer" in result


@pytest.mark.asyncio
async def test_analyze_with_tool_needed():
    """测试分析 - 需要工具"""
    # 模拟需要工具的响应
    response = '{"need_tool": true, "tool_calls": [{"name": "mock_tool", "arguments": {"query": "test"}}]}'
    adapter = MockAIAdapter(response)
    engine = DecisionEngine(adapter)

    result = await engine.analyze("查询测试")

    assert result["need_tool"] is True
    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["name"] == "mock_tool"


@pytest.mark.asyncio
async def test_analyze_with_system_prompt(decision_engine):
    """测试带系统提示的分析"""
    result = await decision_engine.analyze(
        "你好",
        system_prompt="你是法律顾问",
    )

    assert result["need_tool"] is False


@pytest.mark.asyncio
async def test_analyze_with_available_tools(decision_engine, tool_manager_with_mock):
    """测试指定可用工具的分析"""
    result = await decision_engine.analyze(
        "查询测试",
        available_tools=["mock_tool"],
    )

    assert "need_tool" in result


@pytest.mark.asyncio
async def test_execute_with_tools(decision_engine, tool_manager_with_mock):
    """测试执行工具调用"""
    tool_calls = [
        {"name": "mock_tool", "arguments": {"query": "test"}},
    ]

    result = await decision_engine.execute_with_tools("测试问题", tool_calls)

    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.asyncio
async def test_execute_with_tools_failure():
    """测试工具调用失败"""
    # 清理工具管理器
    tool_manager.unregister("nonexistent")

    adapter = MockAIAdapter("工具调用失败的回答")
    engine = DecisionEngine(adapter)

    tool_calls = [
        {"name": "nonexistent", "arguments": {}},
    ]

    result = await engine.execute_with_tools("测试问题", tool_calls)

    assert isinstance(result, str)
    assert len(result) > 0


def test_get_tools_description(decision_engine, tool_manager_with_mock):
    """测试获取工具描述"""
    description = decision_engine._get_tools_description(["mock_tool"])

    assert "mock_tool" in description
    assert "模拟工具" in description


def test_get_tools_description_no_tools(decision_engine):
    """测试无工具时的描述"""
    # 清理工具管理器
    for name in tool_manager.list_tools():
        tool_manager.unregister(name)

    description = decision_engine._get_tools_description()

    assert description == "无可用工具"


def test_parse_decision_valid_json(decision_engine):
    """测试解析有效 JSON"""
    content = '{"need_tool": false, "answer": "测试回答"}'
    result = decision_engine._parse_decision(content)

    assert result["need_tool"] is False
    assert result["answer"] == "测试回答"


def test_parse_decision_with_tool_calls(decision_engine):
    """测试解析工具调用"""
    content = '{"need_tool": true, "tool_calls": [{"name": "tool1", "arguments": {}}]}'
    result = decision_engine._parse_decision(content)

    assert result["need_tool"] is True
    assert len(result["tool_calls"]) == 1


def test_parse_decision_invalid_json(decision_engine):
    """测试解析无效 JSON"""
    content = "这不是 JSON"
    result = decision_engine._parse_decision(content)

    assert result["need_tool"] is False
    assert result["answer"] == content


def test_parse_decision_partial_json(decision_engine):
    """测试解析部分 JSON"""
    content = '这是前缀 {"need_tool": true, "tool_calls": []} 这是后缀'
    result = decision_engine._parse_decision(content)

    assert result["need_tool"] is True


def test_init_decision_engine():
    """测试初始化全局决策引擎"""
    adapter = MockAIAdapter()
    engine = init_decision_engine(adapter)

    assert engine is not None
    assert engine.ai_adapter == adapter
