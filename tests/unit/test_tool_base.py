"""测试工具基类"""

import pytest
from typing import Any

from app.tools.base import BaseTool, ToolParameter, ToolResult


class TestTool(BaseTool):
    """测试工具"""

    name = "test_tool"
    description = "测试工具"
    parameters = [
        ToolParameter(
            name="query",
            type="string",
            description="查询关键词",
            required=True,
        ),
        ToolParameter(
            name="limit",
            type="number",
            description="返回数量",
            required=False,
        ),
    ]

    async def execute(self, **kwargs) -> ToolResult:
        validated = self.validate_params(**kwargs)
        return ToolResult(success=True, data={"query": validated["query"]})


def test_tool_parameter():
    """测试工具参数定义"""
    param = ToolParameter(
        name="query",
        type="string",
        description="查询关键词",
        required=True,
    )
    assert param.name == "query"
    assert param.type == "string"
    assert param.required is True


def test_tool_parameter_optional():
    """测试可选参数"""
    param = ToolParameter(
        name="limit",
        type="number",
        description="返回数量",
    )
    assert param.required is False


def test_tool_parameter_with_enum():
    """测试带枚举的参数"""
    param = ToolParameter(
        name="order",
        type="string",
        description="排序方式",
        enum=["asc", "desc"],
    )
    assert param.enum == ["asc", "desc"]


def test_tool_result_success():
    """测试成功的工具结果"""
    result = ToolResult(success=True, data={"key": "value"})
    assert result.success is True
    assert result.data == {"key": "value"}
    assert result.error is None


def test_tool_result_failure():
    """测试失败的工具结果"""
    result = ToolResult(success=False, error="执行失败")
    assert result.success is False
    assert result.error == "执行失败"


def test_tool_init():
    """测试工具初始化"""
    tool = TestTool()
    assert tool.name == "test_tool"
    assert tool.description == "测试工具"
    assert len(tool.parameters) == 2


def test_tool_get_schema():
    """测试获取工具 Schema"""
    tool = TestTool()
    schema = tool.get_schema()

    assert schema["type"] == "object"
    assert "query" in schema["properties"]
    assert "limit" in schema["properties"]
    assert "query" in schema["required"]
    assert "limit" not in schema["required"]


def test_tool_validate_params_valid():
    """测试参数验证 - 有效参数"""
    tool = TestTool()
    validated = tool.validate_params(query="测试", limit=10)

    assert validated["query"] == "测试"
    assert validated["limit"] == 10


def test_tool_validate_params_missing_required():
    """测试参数验证 - 缺少必需参数"""
    tool = TestTool()

    with pytest.raises(ValueError, match="缺少必需参数"):
        tool.validate_params(limit=10)


def test_tool_validate_params_wrong_type():
    """测试参数验证 - 类型错误"""
    tool = TestTool()

    with pytest.raises(ValueError, match="必须是字符串类型"):
        tool.validate_params(query=123)


def test_tool_validate_params_with_enum():
    """测试参数验证 - 枚举检查"""

    class EnumTool(BaseTool):
        name = "enum_tool"
        description = "枚举工具"
        parameters = [
            ToolParameter(
                name="order",
                type="string",
                description="排序方式",
                required=True,
                enum=["asc", "desc"],
            )
        ]

        async def execute(self, **kwargs) -> ToolResult:
            return ToolResult(success=True)

    tool = EnumTool()

    # 有效值
    validated = tool.validate_params(order="asc")
    assert validated["order"] == "asc"

    # 无效值
    with pytest.raises(ValueError, match="必须是以下值之一"):
        tool.validate_params(order="invalid")


@pytest.mark.asyncio
async def test_tool_execute():
    """测试工具执行"""
    tool = TestTool()
    result = await tool.execute(query="测试")

    assert result.success is True
    assert result.data == {"query": "测试"}


@pytest.mark.asyncio
async def test_tool_execute_with_validation():
    """测试工具执行带参数验证"""
    tool = TestTool()

    with pytest.raises(ValueError):
        await tool.execute()
