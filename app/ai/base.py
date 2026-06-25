"""AI 适配器基类"""

from abc import ABC, abstractmethod
from typing import List, Optional

from pydantic import BaseModel, Field


class AIMessage(BaseModel):
    """AI 消息"""

    role: str = Field(..., description="消息角色: system/user/assistant/tool")
    content: str = Field(..., description="消息内容")
    name: Optional[str] = Field(None, description="工具名称（role=tool 时使用）")


class ToolDefinition(BaseModel):
    """工具定义"""

    name: str = Field(..., description="工具名称")
    description: str = Field(..., description="工具描述")
    parameters: dict = Field(..., description="参数 JSON Schema")


class ToolCall(BaseModel):
    """工具调用"""

    id: str = Field(..., description="调用 ID")
    name: str = Field(..., description="工具名称")
    arguments: str = Field(..., description="参数 JSON 字符串")


class AIResponse(BaseModel):
    """AI 响应"""

    content: Optional[str] = Field(None, description="文本内容")
    tool_calls: Optional[List[ToolCall]] = Field(None, description="工具调用列表")
    usage: Optional[dict] = Field(None, description="token 使用量")


class BaseAIAdapter(ABC):
    """AI 适配器基类"""

    def __init__(self, api_key: str, model: str, **kwargs):
        self.api_key = api_key
        self.model = model
        self.extra_kwargs = kwargs

    @abstractmethod
    async def chat(
        self,
        messages: List[AIMessage],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AIResponse:
        """发送聊天请求

        Args:
            messages: 消息列表
            tools: 可用工具列表（如果模型支持工具调用）
            temperature: 温度参数
            max_tokens: 最大 token 数

        Returns:
            AIResponse: AI 响应
        """
        pass

    @abstractmethod
    async def validate(self) -> bool:
        """验证 API 配置是否有效

        Returns:
            bool: 配置是否有效
        """
        pass

    def _convert_tools(self, tools: List[ToolDefinition]) -> List[dict]:
        """将工具定义转换为 API 格式

        Args:
            tools: 工具定义列表

        Returns:
            List[dict]: API 格式的工具列表
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in tools
        ]
