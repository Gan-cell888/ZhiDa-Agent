"""测试法律数据库查询工具"""

import pytest

from app.tools.legal_db import LegalDBTool


@pytest.fixture
def legal_db_tool():
    """创建法律数据库查询工具实例"""
    return LegalDBTool()


def test_legal_db_tool_init(legal_db_tool):
    """测试工具初始化"""
    assert legal_db_tool.name == "legal_database"
    assert legal_db_tool.description == "查询法律法规、司法解释和案例"


def test_legal_db_tool_schema(legal_db_tool):
    """测试工具 Schema"""
    schema = legal_db_tool.get_schema()

    assert schema["type"] == "object"
    assert "query" in schema["properties"]
    assert "type" in schema["properties"]
    assert "category" in schema["properties"]
    assert "query" in schema["required"]


@pytest.mark.asyncio
async def test_search_laws_by_keyword(legal_db_tool):
    """测试按关键词搜索法规"""
    result = await legal_db_tool.execute(query="违约金")

    assert result.success is True
    assert result.data["type"] == "law"
    assert result.data["total"] > 0
    assert any("违约金" in r["title"] for r in result.data["results"])


@pytest.mark.asyncio
async def test_search_laws_by_category(legal_db_tool):
    """测试按类别搜索法规"""
    result = await legal_db_tool.execute(query="合同", category="合同")

    assert result.success is True
    assert all(r["category"] == "合同" for r in result.data["results"])


@pytest.mark.asyncio
async def test_search_cases(legal_db_tool):
    """测试搜索案例"""
    result = await legal_db_tool.execute(query="违约金", type="case")

    assert result.success is True
    assert result.data["type"] == "case"
    assert result.data["total"] > 0


@pytest.mark.asyncio
async def test_search_cases_by_keyword(legal_db_tool):
    """测试按关键词搜索案例"""
    result = await legal_db_tool.execute(query="劳动", type="case")

    assert result.success is True
    assert any("劳动" in r["summary"] for r in result.data["results"])


@pytest.mark.asyncio
async def test_search_no_results(legal_db_tool):
    """测试无结果的搜索"""
    result = await legal_db_tool.execute(query="不存在的法律条文")

    assert result.success is True
    assert result.data["total"] == 0
    assert result.data["results"] == []


@pytest.mark.asyncio
async def test_search_missing_query(legal_db_tool):
    """测试缺少查询参数"""
    result = await legal_db_tool.execute()

    assert result.success is False
    assert "缺少必需参数" in result.error


@pytest.mark.asyncio
async def test_search_law_content(legal_db_tool):
    """测试法规内容"""
    result = await legal_db_tool.execute(query="定金")

    assert result.success is True
    assert result.data["total"] > 0

    law = result.data["results"][0]
    assert "law" in law
    assert "chapter" in law
    assert "article" in law
    assert "content" in law


@pytest.mark.asyncio
async def test_search_case_fields(legal_db_tool):
    """测试案例字段"""
    result = await legal_db_tool.execute(query="房屋", type="case")

    assert result.success is True
    if result.data["total"] > 0:
        case = result.data["results"][0]
        assert "id" in case
        assert "title" in case
        assert "court" in case
        assert "date" in case
        assert "summary" in case
