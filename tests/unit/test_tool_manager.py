"""测试工具管理器"""

import pytest
from typing import Any

from app.services.tool_manager import ToolManager
from app.tools.base import BaseTool, ToolParameter, ToolResult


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
        return ToolResult(success=True, data={"query": kwargs.get("query")})


class AnotherTool(BaseTool):
    """另一个模拟工具"""

    name = "another_tool"
    description = "另一个工具"
    parameters = []

    async def execute(self, **kwargs) -> ToolResult:
        return ToolResult(success=True, data="another")


@pytest.fixture
def tool_manager():
    """创建工具管理器实例"""
    return ToolManager()


@pytest.fixture
def tool_manager_with_tools(tool_manager):
    """创建带工具的管理器"""
    tool_manager.register(MockTool())
    tool_manager.register(AnotherTool())
    return tool_manager


def test_tool_manager_init(tool_manager):
    """测试管理器初始化"""
    assert tool_manager.list_tools() == []


def test_register_tool(tool_manager):
    """测试注册工具"""
    tool = MockTool()
    tool_manager.register(tool)

    assert "mock_tool" in tool_manager.list_tools()
    assert tool_manager.get("mock_tool") == tool


def test_unregister_tool(tool_manager_with_tools):
    """测试取消注册工具"""
    result = tool_manager_with_tools.unregister("mock_tool")

    assert result is True
    assert "mock_tool" not in tool_manager_with_tools.list_tools()


def test_unregister_nonexistent_tool(tool_manager):
    """测试取消注册不存在的工具"""
    result = tool_manager.unregister("nonexistent")

    assert result is False


def test_get_tool(tool_manager_with_tools):
    """测试获取工具"""
    tool = tool_manager_with_tools.get("mock_tool")

    assert tool is not None
    assert tool.name == "mock_tool"


def test_get_nonexistent_tool(tool_manager):
    """测试获取不存在的工具"""
    tool = tool_manager.get("nonexistent")

    assert tool is None


def test_list_tools(tool_manager_with_tools):
    """测试列出工具"""
    tools = tool_manager_with_tools.list_tools()

    assert len(tools) == 2
    assert "mock_tool" in tools
    assert "another_tool" in tools


def test_get_definitions(tool_manager_with_tools):
    """测试获取工具定义"""
    definitions = tool_manager_with_tools.get_definitions()

    assert len(definitions) == 2
    assert any(d.name == "mock_tool" for d in definitions)
    assert any(d.name == "another_tool" for d in definitions)


def test_get_definitions_by_names(tool_manager_with_tools):
    """测试按名称获取工具定义"""
    definitions = tool_manager_with_tools.get_definitions(["mock_tool"])

    assert len(definitions) == 1
    assert definitions[0].name == "mock_tool"


def test_get_definitions_schema(tool_manager_with_tools):
    """测试工具定义的 Schema"""
    definitions = tool_manager_with_tools.get_definitions(["mock_tool"])

    assert len(definitions) == 1
    schema = definitions[0].parameters
    assert "query" in schema["properties"]
    assert "query" in schema["required"]


@pytest.mark.asyncio
async def test_execute_tool(tool_manager_with_tools):
    """测试执行工具"""
    result = await tool_manager_with_tools.execute("mock_tool", query="测试")

    assert result.success is True
    assert result.data["query"] == "测试"


@pytest.mark.asyncio
async def test_execute_nonexistent_tool(tool_manager):
    """测试执行不存在的工具"""
    result = await tool_manager.execute("nonexistent")

    assert result.success is False
    assert "工具不存在" in result.error


@pytest.mark.asyncio
async def test_execute_by_definition(tool_manager_with_tools):
    """测试根据定义执行工具"""
    result = await tool_manager_with_tools.execute_by_definition(
        "mock_tool",
        {"query": "测试"},
    )

    assert result.success is True
    assert result.data["query"] == "测试"
