"""动态 AI 适配器与流式降级测试"""

import pytest

from app.ai.base import AIMessage, AIResponse, BaseAIAdapter
from app.ai.dynamic import DynamicAIAdapter
from app.services.decision import DecisionEngine


class PlainAdapter(BaseAIAdapter):
    """不支持 chat_stream 的适配器（验证流式降级）"""

    def __init__(self):
        super().__init__("test_key", "test_model")

    async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000):
        return AIResponse(content="A" * 50)

    async def validate(self):
        return True


class CapturingAdapter(DynamicAIAdapter):
    """记录输入消息的适配器"""

    def __init__(self):
        super().__init__("openai", "test_key", model="test-model")
        self.captured = []

    async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000):
        self.captured.append(list(messages))
        return AIResponse(content="ok")


def test_split_system_merges_multiple_system_messages():
    """Claude system 消息应合并而非互相覆盖"""
    messages = [
        AIMessage(role="system", content="角色设定"),
        AIMessage(role="user", content="问题1"),
        AIMessage(role="system", content="工具结果提示"),
        AIMessage(role="user", content="问题2"),
    ]

    system, chat_messages = DynamicAIAdapter._split_system(messages)

    assert "角色设定" in system
    assert "工具结果提示" in system
    # system 消息不再出现在对话消息中
    assert all(m["role"] != "system" for m in chat_messages)
    assert [m["content"] for m in chat_messages] == ["问题1", "问题2"]


def test_split_system_empty():
    """无 system 消息时返回空字符串"""
    messages = [AIMessage(role="user", content="hi")]
    system, chat_messages = DynamicAIAdapter._split_system(messages)
    assert system == ""
    assert chat_messages == [{"role": "user", "content": "hi"}]


async def test_stream_answer_degrades_without_chat_stream():
    """适配器不支持 chat_stream 时，流式回答退化为分段输出"""
    engine = DecisionEngine(PlainAdapter())

    chunks = []
    async for chunk in engine.stream_answer(question="你好"):
        chunks.append(chunk)

    assert chunks
    assert "".join(chunks) == "A" * 50


async def test_build_messages_includes_history():
    """回答消息应包含对话历史"""
    adapter = CapturingAdapter()
    engine = DecisionEngine(adapter)

    history = [
        AIMessage(role="user", content="历史问题"),
        AIMessage(role="assistant", content="历史回答"),
    ]
    await engine.answer(
        question="新问题",
        system_prompt="角色设定",
        history=history,
    )

    contents = [m.content for m in adapter.captured[0]]
    assert "历史问题" in contents
    assert "历史回答" in contents
    assert contents[-1] == "新问题"
    assert adapter.captured[0][0].role == "system"


async def test_analyze_includes_history():
    """决策分析应包含对话历史"""
    adapter = CapturingAdapter()
    engine = DecisionEngine(adapter)

    history = [AIMessage(role="user", content="之前的对话")]
    decision = await engine.analyze(
        question="新问题",
        available_tools=[],
        history=history,
    )

    assert decision["need_tool"] is False
    contents = [m.content for m in adapter.captured[0]]
    assert "之前的对话" in contents
