"""文件读取工具"""

from pathlib import Path
from typing import Optional

from app.tools.base import BaseTool, ToolParameter, ToolResult


class FileReaderTool(BaseTool):
    """文件读取工具"""

    name = "file_reader"
    description = "读取本地文件内容"
    parameters = [
        ToolParameter(
            name="file_path",
            type="string",
            description="文件路径",
            required=True,
        ),
        ToolParameter(
            name="encoding",
            type="string",
            description="文件编码",
            required=False,
        ),
        ToolParameter(
            name="max_lines",
            type="number",
            description="最大读取行数",
            required=False,
        ),
    ]

    def __init__(self, allowed_dirs: Optional[list[str]] = None):
        """初始化文件读取工具

        Args:
            allowed_dirs: 允许访问的目录列表（为空则不限制）
        """
        self.allowed_dirs = [Path(d) for d in allowed_dirs] if allowed_dirs else []

    async def execute(self, **kwargs) -> ToolResult:
        """执行文件读取

        Args:
            file_path: 文件路径
            encoding: 文件编码
            max_lines: 最大读取行数

        Returns:
            ToolResult: 文件内容
        """
        try:
            validated = self.validate_params(**kwargs)
            file_path = Path(validated["file_path"])
            encoding = validated.get("encoding", "utf-8")
            max_lines = validated.get("max_lines")

            # 安全检查
            security_check = self._check_security(file_path)
            if security_check:
                return ToolResult(success=False, error=security_check)

            # 检查文件是否存在
            if not file_path.exists():
                return ToolResult(
                    success=False,
                    error=f"文件不存在: {file_path}",
                )

            # 检查是否是文件
            if not file_path.is_file():
                return ToolResult(
                    success=False,
                    error=f"不是文件: {file_path}",
                )

            # 读取文件
            content = file_path.read_text(encoding=encoding)

            # 按行数限制
            if max_lines:
                lines = content.split("\n")
                content = "\n".join(lines[:max_lines])
                if len(lines) > max_lines:
                    content += f"\n... (共 {len(lines)} 行，已截取前 {max_lines} 行)"

            return ToolResult(
                success=True,
                data={
                    "file_path": str(file_path),
                    "content": content,
                    "size": file_path.stat().st_size,
                },
            )

        except UnicodeDecodeError:
            return ToolResult(
                success=False,
                error=f"无法使用 {encoding} 编码读取文件，请尝试其他编码",
            )
        except Exception as e:
            return ToolResult(success=False, error=str(e))

    def _check_security(self, file_path: Path) -> Optional[str]:
        """安全检查

        Args:
            file_path: 文件路径

        Returns:
            Optional[str]: 错误信息，None 表示通过
        """
        # 如果没有限制目录，跳过检查
        if not self.allowed_dirs:
            return None

        # 解析绝对路径
        try:
            resolved = file_path.resolve()
        except Exception:
            return "无法解析文件路径"

        # 检查是否在允许的目录下
        for allowed_dir in self.allowed_dirs:
            try:
                allowed_resolved = allowed_dir.resolve()
                if resolved.is_relative_to(allowed_resolved):
                    return None
            except Exception:
                continue

        return f"文件不在允许访问的目录范围内: {file_path}"
