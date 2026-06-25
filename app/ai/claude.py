"""Claude 适配器"""

from typing import List, Optional

from anthropic import AsyncAnthropic

from app.ai.base import (
    AIMessage,
    AIResponse,
    BaseAIAdapter,
    ToolCall,
    ToolDefinition,
)


class ClaudeAdapter(BaseAIAdapter):
    """Claude 适配器"""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-sonnet-20240229",
        **kwargs,
    ):
        super().__init__(api_key, model, **kwargs)
        self.client = AsyncAnthropic(api_key=api_key)

    async def chat(
        self,
        messages: List[AIMessage],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AIResponse:
        """发送聊天请求到 Claude API"""

        # 分离系统消息和用户消息
        system_prompt = None
        claude_messages = []

        for msg in messages:
            if msg.role == "system":
                system_prompt = msg.content
            else:
                claude_messages.append({"role": msg.role, "content": msg.content})

        # 构建请求参数
        kwargs = {
            "model": self.model,
            "messages": claude_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if system_prompt:
            kwargs["system"] = system_prompt

        # 添加工具定义
        if tools:
            kwargs["tools"] = self._convert_claude_tools(tools)

        # 发送请求
        response = await self.client.messages.create(**kwargs)

        # 解析响应
        content = None
        tool_calls = None

        for block in response.content:
            if block.type == "text":
                content = block.text
            elif block.type == "tool_use":
                if tool_calls is None:
                    tool_calls = []
                tool_calls.append(
                    ToolCall(
                        id=block.id,
                        name=block.name,
                        arguments=str(block.input),
                    )
                )

        # 构建响应
        ai_response = AIResponse(content=content, tool_calls=tool_calls)

        # 添加使用量信息
        if response.usage:
            ai_response.usage = {
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens + response.usage.output_tokens,
            }

        return ai_response

    async def validate(self) -> bool:
        """验证 API 配置是否有效"""
        try:
            response = await self.client.messages.create(
                model=self.model,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5,
            )
            return True
        except Exception:
            return False

    def _convert_claude_tools(self, tools: List[ToolDefinition]) -> List[dict]:
        """将工具定义转换为 Claude API 格式

        Args:
            tools: 工具定义列表

        Returns:
            List[dict]: Claude API 格式的工具列表
        """
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.parameters,
            }
            for tool in tools
        ]
