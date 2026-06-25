"""测试文件读取工具"""

import pytest
from pathlib import Path

from app.tools.file_reader import FileReaderTool


@pytest.fixture
def file_reader_tool():
    """创建文件读取工具实例"""
    return FileReaderTool()


@pytest.fixture
def test_file(tmp_path):
    """创建测试文件"""
    file_path = tmp_path / "test.txt"
    file_path.write_text("测试内容\n第二行\n第三行", encoding="utf-8")
    return file_path


@pytest.fixture
def restricted_file_reader(tmp_path):
    """创建限制目录的文件读取工具"""
    return FileReaderTool(allowed_dirs=[str(tmp_path)])


def test_file_reader_init(file_reader_tool):
    """测试工具初始化"""
    assert file_reader_tool.name == "file_reader"
    assert file_reader_tool.allowed_dirs == []


def test_file_reader_schema(file_reader_tool):
    """测试工具 Schema"""
    schema = file_reader_tool.get_schema()

    assert schema["type"] == "object"
    assert "file_path" in schema["properties"]
    assert "encoding" in schema["properties"]
    assert "max_lines" in schema["properties"]
    assert "file_path" in schema["required"]


@pytest.mark.asyncio
async def test_read_file(file_reader_tool, test_file):
    """测试读取文件"""
    result = await file_reader_tool.execute(file_path=str(test_file))

    assert result.success is True
    assert "测试内容" in result.data["content"]
    assert result.data["file_path"] == str(test_file)
    assert result.data["size"] > 0


@pytest.mark.asyncio
async def test_read_file_with_encoding(file_reader_tool, test_file):
    """测试指定编码读取"""
    result = await file_reader_tool.execute(
        file_path=str(test_file),
        encoding="utf-8",
    )

    assert result.success is True
    assert "测试内容" in result.data["content"]


@pytest.mark.asyncio
async def test_read_file_with_max_lines(file_reader_tool, test_file):
    """测试限制行数读取"""
    result = await file_reader_tool.execute(
        file_path=str(test_file),
        max_lines=2,
    )

    assert result.success is True
    assert "第二行" in result.data["content"]
    assert "第三行" not in result.data["content"]
    assert "截取前 2 行" in result.data["content"]


@pytest.mark.asyncio
async def test_read_file_not_found(file_reader_tool):
    """测试文件不存在"""
    result = await file_reader_tool.execute(file_path="/nonexistent/file.txt")

    assert result.success is False
    assert "文件不存在" in result.error


@pytest.mark.asyncio
async def test_read_directory(file_reader_tool, tmp_path):
    """测试读取目录"""
    result = await file_reader_tool.execute(file_path=str(tmp_path))

    assert result.success is False
    assert "不是文件" in result.error


@pytest.mark.asyncio
async def test_read_missing_path(file_reader_tool):
    """测试缺少文件路径"""
    result = await file_reader_tool.execute()

    assert result.success is False
    assert "缺少必需参数" in result.error


@pytest.mark.asyncio
async def test_read_with_allowed_dirs(restricted_file_reader, test_file):
    """测试限制目录 - 允许的目录"""
    result = await restricted_file_reader.execute(file_path=str(test_file))

    assert result.success is True


@pytest.mark.asyncio
async def test_read_outside_allowed_dirs(restricted_file_reader):
    """测试限制目录 - 不允许的目录"""
    result = await restricted_file_reader.execute(file_path="/etc/passwd")

    assert result.success is False
    assert "不在允许访问的目录范围内" in result.error


@pytest.mark.asyncio
async def test_read_file_size(file_reader_tool, test_file):
    """测试文件大小"""
    result = await file_reader_tool.execute(file_path=str(test_file))

    assert result.success is True
    assert result.data["size"] > 0
