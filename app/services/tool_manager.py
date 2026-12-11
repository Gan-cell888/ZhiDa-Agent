"""工具管理器"""

from typing import Dict, List, Optional

from app.ai.base import ToolDefinition
from app.tools.base import BaseTool, ToolResult


class ToolManager:
    """工具管理器"""

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """注册工具

        Args:
            tool: 工具实例
        """
        self._tools[tool.name] = tool

    def unregister(self, tool_name: str) -> bool:
        """取消注册工具

        Args:
            tool_name: 工具名称

        Returns:
            bool: 是否成功取消注册
        """
        if tool_name in self._tools:
            del self._tools[tool_name]
            return True
        return False

    def get(self, tool_name: str) -> Optional[BaseTool]:
        """获取工具

        Args:
            tool_name: 工具名称

        Returns:
            Optional[BaseTool]: 工具实例
        """
        return self._tools.get(tool_name)

    def list_tools(self) -> List[str]:
        """获取所有工具名称

        Returns:
            List[str]: 工具名称列表
        """
        return list(self._tools.keys())

    def get_definitions(self, tool_names: Optional[List[str]] = None) -> List[ToolDefinition]:
        """获取工具定义（用于 AI 模型）

        Args:
            tool_names: 工具名称列表（为空则返回所有）

        Returns:
            List[ToolDefinition]: 工具定义列表
        """
        definitions = []

        for name, tool in self._tools.items():
            # 如果指定了工具名称，只返回指定的工具
            if tool_names and name not in tool_names:
                continue

            definitions.append(
                ToolDefinition(
                    name=tool.name,
                    description=tool.description,
                    parameters=tool.get_schema(),
                )
            )

        return definitions

    async def execute(self, tool_name: str, **kwargs) -> ToolResult:
        """执行工具

        Args:
            tool_name: 工具名称
            **kwargs: 工具参数

        Returns:
            ToolResult: 执行结果
        """
        tool = self._tools.get(tool_name)
        if not tool:
            return ToolResult(
                success=False,
                error=f"工具不存在: {tool_name}",
            )

        return await tool.execute(**kwargs)

    async def execute_by_definition(
        self,
        tool_name: str,
        arguments: dict,
    ) -> ToolResult:
        """根据工具定义执行（用于 AI 模型调用）

        Args:
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            ToolResult: 执行结果
        """
        return await self.execute(tool_name, **arguments)


# 全局工具管理器实例
tool_manager = ToolManager()


def setup_default_tools() -> None:
    """注册内置工具（幂等，可安全多次调用）

    安全说明：
    - FileReaderTool 限制在 DATA_DIR 下，防止任意文件读取
    - 每个请求只能使用角色声明的工具（由调用方白名单过滤）
    """
    from app.config import settings
    from app.tools.file_reader import FileReaderTool
    from app.tools.legal_db import LegalDBTool
    from app.tools.web_search import WebSearchTool

    tool_manager.register(WebSearchTool())
    tool_manager.register(LegalDBTool())
    tool_manager.register(FileReaderTool(allowed_dirs=[str(settings.DATA_DIR)]))
