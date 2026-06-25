"""自定义 API 适配器（OpenAI 兼容）"""

from typing import List, Optional

from openai import AsyncOpenAI

from app.ai.base import (
    AIMessage,
    AIResponse,
    BaseAIAdapter,
    ToolCall,
    ToolDefinition,
)


class CustomAPIAdapter(BaseAIAdapter):
    """自定义 API 适配器（兼容 OpenAI API 格式）

    支持任意兼容 OpenAI API 格式的服务，如：
    - Azure OpenAI
    - 本地部署的 LLM（如 Ollama、vLLM、LocalAI）
    - 其他第三方 API 服务
    """

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        **kwargs,
    ):
        super().__init__(api_key, model, **kwargs)
        self.base_url = base_url
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
        )

    async def chat(
        self,
        messages: List[AIMessage],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AIResponse:
        """发送聊天请求到自定义 API"""

        # 转换消息格式
        openai_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

        # 构建请求参数
        kwargs = {
            "model": self.model,
            "messages": openai_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        # 添加工具定义（如果 API 支持）
        if tools:
            kwargs["tools"] = self._convert_tools(tools)
            kwargs["tool_choice"] = "auto"

        # 发送请求
        response = await self.client.chat.completions.create(**kwargs)

        # 解析响应
        choice = response.choices[0]
        message = choice.message

        # 构建响应
        ai_response = AIResponse(content=message.content)

        # 处理工具调用
        if message.tool_calls:
            ai_response.tool_calls = [
                ToolCall(
                    id=tc.id,
                    name=tc.function.name,
                    arguments=tc.function.arguments,
                )
                for tc in message.tool_calls
            ]

        # 添加使用量信息
        if response.usage:
            ai_response.usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }

        return ai_response

    async def validate(self) -> bool:
        """验证 API 配置是否有效"""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5,
            )
            return True
        except Exception:
            return False
