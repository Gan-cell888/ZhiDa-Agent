"""动态 AI 适配器 - 根据前端配置创建，支持流式输出"""

from typing import AsyncIterator, List, Optional

from app.ai.base import AIMessage, AIResponse, BaseAIAdapter


class DynamicAIAdapter(BaseAIAdapter):
    """动态 AI 适配器 - 根据配置创建

    支持 openai / claude / custom（OpenAI 兼容）三种提供商，
    并通过 chat_stream 提供真正的流式输出。
    """

    def __init__(self, provider: str, api_key: str, base_url: str = "", model: str = ""):
        super().__init__(api_key, model, base_url=base_url)
        self.provider = provider
        self.base_url = base_url or ""
        self._client = None

    def _get_client(self):
        if self._client is None:
            if self.provider in ("openai", "custom"):
                from openai import AsyncOpenAI

                base_url = self.base_url.rstrip("/") if self.base_url else ""
                if self.provider == "custom":
                    # 自定义 API：如果 URL 不以 /v1 结尾，自动添加
                    if base_url and not base_url.endswith("/v1"):
                        base_url = base_url + "/v1"
                else:
                    base_url = base_url or "https://api.openai.com/v1"

                self._client = AsyncOpenAI(
                    api_key=self.api_key,
                    base_url=base_url,
                )
            elif self.provider == "claude":
                from anthropic import AsyncAnthropic

                self._client = AsyncAnthropic(api_key=self.api_key)
        return self._client

    @staticmethod
    def _split_system(messages: List[AIMessage]):
        """合并所有 system 消息（避免 Claude 覆盖问题），返回 (system, chat_messages)"""
        system_parts = [m.content for m in messages if m.role == "system"]
        chat_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role != "system"
        ]
        return "\n\n".join(system_parts), chat_messages

    async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000) -> AIResponse:
        client = self._get_client()

        if self.provider in ("openai", "custom"):
            system, chat_messages = self._split_system(messages)
            openai_messages = []
            if system:
                openai_messages.append({"role": "system", "content": system})
            openai_messages.extend(chat_messages)

            response = await client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            content = response.choices[0].message.content if response.choices else ""
            return AIResponse(content=content)

        elif self.provider == "claude":
            system, claude_messages = self._split_system(messages)
            kwargs = {
                "model": self.model,
                "messages": claude_messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            if system:
                kwargs["system"] = system

            response = await client.messages.create(**kwargs)
            content = response.content[0].text if response.content else ""
            return AIResponse(content=content)

        return AIResponse(content="")

    async def chat_stream(
        self, messages, tools=None, temperature=0.7, max_tokens=2000
    ) -> AsyncIterator[str]:
        """流式输出回答内容（逐段 yield 文本）"""
        client = self._get_client()

        if self.provider in ("openai", "custom"):
            system, chat_messages = self._split_system(messages)
            openai_messages = []
            if system:
                openai_messages.append({"role": "system", "content": system})
            openai_messages.extend(chat_messages)

            stream = await client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            async for event in stream:
                if event.choices and event.choices[0].delta and event.choices[0].delta.content:
                    yield event.choices[0].delta.content

        elif self.provider == "claude":
            system, claude_messages = self._split_system(messages)
            kwargs = {
                "model": self.model,
                "messages": claude_messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            if system:
                kwargs["system"] = system

            async with client.messages.stream(**kwargs) as stream:
                async for text in stream.text_stream:
                    if text:
                        yield text

    async def validate(self) -> bool:
        try:
            await self.chat([AIMessage(role="user", content="hi")])
            return True
        except Exception:
            return False
