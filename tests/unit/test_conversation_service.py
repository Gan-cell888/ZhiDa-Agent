"""测试对话服务"""

import pytest
from pathlib import Path
from unittest.mock import patch

from app.models.conversation import MessageRole
from app.services.conversation import ConversationService


@pytest.fixture
def tmp_db_file(tmp_path):
    """创建临时数据库文件"""
    return tmp_path / "conversations.db"


@pytest.fixture
async def conversation_service(tmp_db_file):
    """创建对话服务实例"""
    with patch("app.services.conversation.settings") as mock_settings:
        mock_settings.CONVERSATIONS_DB = tmp_db_file
        service = ConversationService()
        await service.init_db()
    return service


@pytest.mark.asyncio
async def test_create_conversation(conversation_service):
    """测试创建对话"""
    conv = await conversation_service.create_conversation("role_001")

    assert conv.id.startswith("conv_")
    assert conv.role_id == "role_001"
    assert conv.messages == []


@pytest.mark.asyncio
async def test_get_conversation(conversation_service):
    """测试获取对话"""
    created = await conversation_service.create_conversation("role_001")
    conv = await conversation_service.get_conversation(created.id)

    assert conv is not None
    assert conv.id == created.id
    assert conv.role_id == "role_001"


@pytest.mark.asyncio
async def test_get_conversation_not_found(conversation_service):
    """测试获取不存在的对话"""
    conv = await conversation_service.get_conversation("nonexistent")
    assert conv is None


@pytest.mark.asyncio
async def test_add_message(conversation_service):
    """测试添加消息"""
    conv = await conversation_service.create_conversation("role_001")

    message = await conversation_service.add_message(
        conv.id, MessageRole.USER, "测试问题"
    )

    assert message.id.startswith("msg_")
    assert message.role == MessageRole.USER
    assert message.content == "测试问题"


@pytest.mark.asyncio
async def test_add_multiple_messages(conversation_service):
    """测试添加多条消息"""
    conv = await conversation_service.create_conversation("role_001")

    await conversation_service.add_message(conv.id, MessageRole.USER, "问题1")
    await conversation_service.add_message(conv.id, MessageRole.ASSISTANT, "回答1")
    await conversation_service.add_message(conv.id, MessageRole.USER, "问题2")

    updated_conv = await conversation_service.get_conversation(conv.id)
    assert len(updated_conv.messages) == 3


@pytest.mark.asyncio
async def test_add_message_with_tool_calls(conversation_service):
    """测试添加带工具调用的消息"""
    conv = await conversation_service.create_conversation("role_001")

    tool_calls = [{"tool_name": "legal_database", "parameters": {"query": "违约金"}}]
    message = await conversation_service.add_message(
        conv.id, MessageRole.ASSISTANT, "调用工具", tool_calls=tool_calls
    )

    assert message.tool_calls is not None
    assert len(message.tool_calls) == 1


@pytest.mark.asyncio
async def test_list_conversations(conversation_service):
    """测试对话列表"""
    await conversation_service.create_conversation("role_001")
    await conversation_service.create_conversation("role_002")

    conversations = await conversation_service.list_conversations()
    assert len(conversations) == 2


@pytest.mark.asyncio
async def test_delete_conversation(conversation_service):
    """测试删除对话"""
    conv = await conversation_service.create_conversation("role_001")
    await conversation_service.add_message(conv.id, MessageRole.USER, "测试消息")

    result = await conversation_service.delete_conversation(conv.id)
    assert result is True

    deleted = await conversation_service.get_conversation(conv.id)
    assert deleted is None


@pytest.mark.asyncio
async def test_delete_conversation_not_found(conversation_service):
    """测试删除不存在的对话"""
    result = await conversation_service.delete_conversation("nonexistent")
    assert result is False


@pytest.mark.asyncio
async def test_persistence(tmp_db_file):
    """测试持久化"""
    # 创建服务并添加对话
    with patch("app.services.conversation.settings") as mock_settings:
        mock_settings.CONVERSATIONS_DB = tmp_db_file
        service1 = ConversationService()
        await service1.init_db()
        await service1.create_conversation("role_001")

    # 重新加载服务
    with patch("app.services.conversation.settings") as mock_settings:
        mock_settings.CONVERSATIONS_DB = tmp_db_file
        service2 = ConversationService()
        await service2.init_db()
        conversations = await service2.list_conversations()

    assert len(conversations) == 1
    assert conversations[0].role_id == "role_001"
