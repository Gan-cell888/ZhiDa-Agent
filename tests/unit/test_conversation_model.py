"""测试对话模型"""

import pytest
from pydantic import ValidationError

from app.models.conversation import (
    ChatRequest,
    ChatResponse,
    Conversation,
    Message,
    MessageRole,
    ToolCall,
)


def test_message_role_enum():
    """测试消息角色枚举"""
    assert MessageRole.USER == "user"
    assert MessageRole.ASSISTANT == "assistant"
    assert MessageRole.SYSTEM == "system"
    assert MessageRole.TOOL == "tool"


def test_tool_call():
    """测试工具调用"""
    tool_call = ToolCall(
        tool_name="legal_database",
        parameters={"query": "违约金"},
        result="查询结果",
    )
    assert tool_call.tool_name == "legal_database"
    assert tool_call.parameters == {"query": "违约金"}
    assert tool_call.result == "查询结果"


def test_tool_call_default():
    """测试工具调用默认值"""
    tool_call = ToolCall(tool_name="test_tool")
    assert tool_call.parameters == {}
    assert tool_call.result is None


def test_message_user():
    """测试用户消息"""
    message = Message(
        id="msg_001",
        role=MessageRole.USER,
        content="测试问题",
    )
    assert message.id == "msg_001"
    assert message.role == MessageRole.USER
    assert message.content == "测试问题"
    assert message.tool_calls is None


def test_message_assistant():
    """测试助手消息"""
    message = Message(
        id="msg_002",
        role=MessageRole.ASSISTANT,
        content="测试回答",
    )
    assert message.role == MessageRole.ASSISTANT


def test_message_with_tool_calls():
    """测试带工具调用的消息"""
    tool_calls = [
        ToolCall(tool_name="legal_database", parameters={"query": "违约金"}),
    ]
    message = Message(
        id="msg_003",
        role=MessageRole.ASSISTANT,
        content="调用工具查询",
        tool_calls=tool_calls,
    )
    assert message.tool_calls is not None
    assert len(message.tool_calls) == 1
    assert message.tool_calls[0].tool_name == "legal_database"


def test_conversation():
    """测试对话模型"""
    conversation = Conversation(
        id="conv_001",
        role_id="role_001",
    )
    assert conversation.id == "conv_001"
    assert conversation.role_id == "role_001"
    assert conversation.messages == []


def test_conversation_with_messages():
    """测试带消息的对话"""
    messages = [
        Message(id="msg_001", role=MessageRole.USER, content="问题1"),
        Message(id="msg_002", role=MessageRole.ASSISTANT, content="回答1"),
    ]
    conversation = Conversation(
        id="conv_001",
        role_id="role_001",
        messages=messages,
    )
    assert len(conversation.messages) == 2


def test_chat_request():
    """测试聊天请求"""
    request = ChatRequest(
        role_id="role_001",
        message="测试问题",
    )
    assert request.role_id == "role_001"
    assert request.message == "测试问题"
    assert request.conversation_id is None


def test_chat_request_with_conversation():
    """测试带对话 ID 的聊天请求"""
    request = ChatRequest(
        role_id="role_001",
        message="继续对话",
        conversation_id="conv_001",
    )
    assert request.conversation_id == "conv_001"


def test_chat_request_empty_message():
    """测试空消息的聊天请求"""
    with pytest.raises(ValidationError):
        ChatRequest(role_id="role_001", message="")


def test_chat_response():
    """测试聊天响应"""
    response = ChatResponse(
        answer="测试回答",
        conversation_id="conv_001",
        tools_used=["legal_database"],
    )
    assert response.answer == "测试回答"
    assert response.conversation_id == "conv_001"
    assert "legal_database" in response.tools_used


def test_chat_response_no_tools():
    """测试无工具的聊天响应"""
    response = ChatResponse(
        answer="测试回答",
        conversation_id="conv_001",
    )
    assert response.tools_used == []
