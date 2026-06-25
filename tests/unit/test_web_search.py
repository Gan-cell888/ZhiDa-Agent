"""测试网络搜索工具"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.tools.base import ToolResult
from app.tools.web_search import WebSearchTool


@pytest.fixture
def web_search_tool():
    """创建网络搜索工具实例"""
    return WebSearchTool(api_key="test_key", engine_id="test_engine")


def test_web_search_tool_init(web_search_tool):
    """测试工具初始化"""
    assert web_search_tool.name == "web_search"
    assert web_search_tool.api_key == "test_key"
    assert web_search_tool.engine_id == "test_engine"


def test_web_search_tool_schema(web_search_tool):
    """测试工具 Schema"""
    schema = web_search_tool.get_schema()

    assert schema["type"] == "object"
    assert "query" in schema["properties"]
    assert "num_results" in schema["properties"]
    assert "query" in schema["required"]


@pytest.mark.asyncio
async def test_web_search_mock():
    """测试模拟搜索"""
    # 不配置 API key，使用模拟搜索
    tool = WebSearchTool(api_key="", engine_id="")

    result = await tool.execute(query="测试查询")

    assert result.success is True
    assert "query" in result.data
    assert "results" in result.data
    assert "note" in result.data
    assert len(result.data["results"]) > 0


@pytest.mark.asyncio
async def test_web_search_with_num_results():
    """测试指定结果数量"""
    tool = WebSearchTool(api_key="", engine_id="")

    result = await tool.execute(query="测试", num_results=2)

    assert result.success is True
    assert len(result.data["results"]) <= 2


@pytest.mark.asyncio
async def test_web_search_google_api():
    """测试 Google API 调用"""
    tool = WebSearchTool(api_key="test_key", engine_id="test_engine")

    # 模拟 API 响应
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "items": [
            {
                "title": "测试标题",
                "link": "https://example.com",
                "snippet": "测试摘要",
            }
        ]
    }
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(
            return_value=MagicMock(get=AsyncMock(return_value=mock_response))
        )
        mock_client.return_value.__aexit__ = AsyncMock()

        result = await tool.execute(query="测试查询")

        assert result.success is True


@pytest.mark.asyncio
async def test_web_search_missing_query():
    """测试缺少查询参数"""
    tool = WebSearchTool()

    result = await tool.execute()

    assert result.success is False
    assert "缺少必需参数" in result.error


@pytest.mark.asyncio
async def test_web_search_error_handling():
    """测试错误处理"""
    tool = WebSearchTool(api_key="test_key", engine_id="test_engine")

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__ = AsyncMock(
            side_effect=Exception("网络错误")
        )

        result = await tool.execute(query="测试")

        assert result.success is False
        assert "网络错误" in result.error
