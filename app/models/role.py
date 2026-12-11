"""角色模型"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class RoleConfig(BaseModel):
    """角色配置"""

    name: str = Field(..., min_length=1, max_length=100, description="角色名称")
    description: str = Field(default="", max_length=500, description="角色描述")
    system_prompt: str = Field(..., min_length=1, description="系统提示词")
    tools: List[str] = Field(default_factory=list, description="可用工具列表")
    model: str = Field(default="openai/gpt-4", description="AI 模型")


class Role(RoleConfig):
    """角色模型"""

    id: str = Field(..., description="角色 ID")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "role_001",
                "name": "法律顾问",
                "description": "专业法律咨询专家",
                "system_prompt": "你是一位专业的法律顾问...",
                "tools": ["legal_database", "file_reader"],
                "model": "openai/gpt-4",
                "created_at": "2026-06-25T10:00:00",
                "updated_at": "2026-06-25T10:00:00",
            }
        }
    )


class RoleCreate(RoleConfig):
    """创建角色请求"""

    pass


class RoleUpdate(BaseModel):
    """更新角色请求"""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    system_prompt: Optional[str] = Field(None, min_length=1)
    tools: Optional[List[str]] = None
    model: Optional[str] = None
