"""对话模型"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class MessageRole(str, Enum):
    """消息角色"""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class ToolCall(BaseModel):
    """工具调用"""

    tool_name: str = Field(..., description="工具名称")
    parameters: dict = Field(default_factory=dict, description="工具参数")
    result: Optional[str] = Field(None, description="工具结果")


class Message(BaseModel):
    """消息模型"""

    id: str = Field(..., description="消息 ID")
    role: MessageRole = Field(..., description="消息角色")
    content: str = Field(..., description="消息内容")
    tool_calls: Optional[List[ToolCall]] = Field(None, description="工具调用列表")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "msg_001",
                "role": "user",
                "content": "合同中的违约金条款如何约定才有效？",
                "created_at": "2026-06-25T10:00:00",
            }
        }
    )


class Conversation(BaseModel):
    """对话模型"""

    id: str = Field(..., description="对话 ID")
    role_id: str = Field(..., description="使用的角色 ID")
    messages: List[Message] = Field(default_factory=list, description="消息列表")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "conv_001",
                "role_id": "role_001",
                "messages": [],
                "created_at": "2026-06-25T10:00:00",
                "updated_at": "2026-06-25T10:00:00",
            }
        }
    )


class ChatRequest(BaseModel):
    """聊天请求"""

    role_id: str = Field(..., description="角色 ID")
    message: str = Field(..., min_length=1, description="用户消息")
    conversation_id: Optional[str] = Field(None, description="对话 ID（续接对话）")
    files: List[str] = Field(default_factory=list, description="文件 ID 列表")
    use_web_search: bool = Field(False, description="是否启用网页搜索")
    regenerate: bool = Field(False, description="是否重新生成上一条回答（不重复写入用户消息）")


class ChatResponse(BaseModel):
    """聊天响应"""

    answer: str = Field(..., description="回答内容")
    conversation_id: str = Field(..., description="对话 ID")
    tools_used: List[str] = Field(default_factory=list, description="使用的工具列表")
    message_id: Optional[str] = Field(None, description="助手消息 ID")
