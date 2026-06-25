"""对话 API 路由"""

import asyncio
import json
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.config import settings
from app.models.conversation import (
    ChatRequest,
    ChatResponse,
    Conversation,
    MessageRole,
)
from app.services import conversation as conversation_module
from app.services import decision as decision_module
from app.services import role as role_module
from app.services.tool_manager import tool_manager
from app.tools.file_reader import FileReaderTool
from app.tools.legal_db import LegalDBTool
from app.tools.web_search import WebSearchTool

router = APIRouter(prefix="/api", tags=["chat"])

# 上传目录
UPLOAD_DIR = settings.DATA_DIR / "uploads"


async def get_or_create_decision_engine():
    """获取或创建决策引擎"""
    if decision_module.decision_engine:
        return decision_module.decision_engine

    # 尝试从前端 localStorage 的配置创建（通过请求头传递）
    # 如果没有配置，返回 None
    return None


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """发送聊天消息

    Args:
        request: 聊天请求

    Returns:
        ChatResponse: 聊天响应
    """
    # 检查决策引擎是否初始化
    if not decision_module.decision_engine:
        raise HTTPException(
            status_code=500,
            detail="请先在设置中配置 AI API",
        )

    # 获取角色
    role = role_module.role_service.get_role(request.role_id)
    if not role:
        raise HTTPException(
            status_code=404,
            detail="角色不存在",
        )

    # 获取或创建对话
    if request.conversation_id:
        conversation = await conversation_module.conversation_service.get_conversation(
            request.conversation_id
        )
        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="对话不存在",
            )
    else:
        conversation = await conversation_module.conversation_service.create_conversation(request.role_id)

    # 添加用户消息
    await conversation_module.conversation_service.add_message(
        conversation.id,
        MessageRole.USER,
        request.message,
    )

    # 读取文件内容
    file_contents = _read_uploaded_files(request.files)

    # 构建完整的消息（包含文件内容）
    full_message = request.message
    if file_contents:
        full_message = f"{request.message}\n\n--- 附件内容 ---\n{file_contents}"

    # 构建可用工具列表
    available_tools = list(role.tools)
    if request.use_web_search and "web_search" not in available_tools:
        available_tools.append("web_search")

    # 注册工具
    _register_role_tools(available_tools)

    # 分析问题
    decision = await decision_module.decision_engine.analyze(
        question=full_message,
        system_prompt=role.system_prompt,
        available_tools=available_tools,
    )

    # 处理决策结果
    tools_used = []
    if decision.get("need_tool"):
        # 执行工具调用
        answer = await decision_module.decision_engine.execute_with_tools(
            question=full_message,
            tool_calls=decision.get("tool_calls", []),
            system_prompt=role.system_prompt,
        )
        tools_used = [tc["name"] for tc in decision.get("tool_calls", [])]
    else:
        answer = decision.get("answer", "")

    # 添加助手消息
    await conversation_module.conversation_service.add_message(
        conversation.id,
        MessageRole.ASSISTANT,
        answer,
    )

    return ChatResponse(
        answer=answer,
        conversation_id=conversation.id,
        tools_used=tools_used,
    )


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """流式发送聊天消息（模拟逐字输出）

    Args:
        request: 聊天请求

    Returns:
        StreamingResponse: SSE 流式响应
    """
    # 检查决策引擎是否初始化
    if not decision_module.decision_engine:
        raise HTTPException(
            status_code=500,
            detail="请先在设置中配置 AI API",
        )

    # 获取角色
    role = role_module.role_service.get_role(request.role_id)
    if not role:
        raise HTTPException(
            status_code=404,
            detail="角色不存在",
        )

    # 获取或创建对话
    if request.conversation_id:
        conversation = await conversation_module.conversation_service.get_conversation(
            request.conversation_id
        )
        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="对话不存在",
            )
    else:
        conversation = await conversation_module.conversation_service.create_conversation(request.role_id)

    # 添加用户消息
    await conversation_module.conversation_service.add_message(
        conversation.id,
        MessageRole.USER,
        request.message,
    )

    # 读取文件内容
    file_contents = _read_uploaded_files(request.files)

    # 构建完整的消息（包含文件内容）
    full_message = request.message
    if file_contents:
        full_message = f"{request.message}\n\n--- 附件内容 ---\n{file_contents}"

    # 构建可用工具列表
    available_tools = list(role.tools)
    if request.use_web_search and "web_search" not in available_tools:
        available_tools.append("web_search")

    # 注册工具
    _register_role_tools(available_tools)

    # 分析问题
    decision = await decision_module.decision_engine.analyze(
        question=full_message,
        system_prompt=role.system_prompt,
        available_tools=available_tools,
    )

    # 处理决策结果
    tools_used = []
    if decision.get("need_tool"):
        answer = await decision_module.decision_engine.execute_with_tools(
            question=full_message,
            tool_calls=decision.get("tool_calls", []),
            system_prompt=role.system_prompt,
        )
        tools_used = [tc["name"] for tc in decision.get("tool_calls", [])]
    else:
        answer = decision.get("answer", "")

    # 添加助手消息
    await conversation_module.conversation_service.add_message(
        conversation.id,
        MessageRole.ASSISTANT,
        answer,
    )

    # 流式输出
    async def generate():
        # 先发送对话 ID 和工具信息
        meta = json.dumps({
            "type": "meta",
            "conversation_id": conversation.id,
            "tools_used": tools_used,
        }, ensure_ascii=False)
        yield f"data: {meta}\n\n"

        # 逐字发送回答内容
        for char in answer:
            chunk = json.dumps({
                "type": "content",
                "content": char,
            }, ensure_ascii=False)
            yield f"data: {chunk}\n\n"
            await asyncio.sleep(0.02)  # 20ms 延迟模拟打字效果

        # 发送结束标记
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/conversations", response_model=List[Conversation])
async def list_conversations(limit: int = 50):
    """获取对话列表"""
    return await conversation_module.conversation_service.list_conversations(limit)


@router.get("/conversations/{conversation_id}", response_model=Conversation)
async def get_conversation(conversation_id: str):
    """获取对话详情"""
    conversation = await conversation_module.conversation_service.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="对话不存在")
    return conversation


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: str):
    """删除对话"""
    result = await conversation_module.conversation_service.delete_conversation(conversation_id)
    if not result:
        raise HTTPException(status_code=404, detail="对话不存在")
    return None


@router.delete("/conversations", status_code=200)
async def delete_all_conversations():
    """删除所有对话"""
    count = await conversation_module.conversation_service.delete_all_conversations()
    return {"deleted": count}


def _register_role_tools(tool_names: List[str]) -> None:
    """注册角色可用的工具

    Args:
        tool_names: 工具名称列表
    """
    # 清除现有工具
    for name in tool_manager.list_tools():
        tool_manager.unregister(name)

    # 注册工具
    for name in tool_names:
        if name == "web_search":
            tool_manager.register(WebSearchTool())
        elif name == "legal_database":
            tool_manager.register(LegalDBTool())
        elif name == "file_reader":
            tool_manager.register(FileReaderTool())


def _read_uploaded_files(file_ids: List[str]) -> str:
    """读取上传文件的内容

    Args:
        file_ids: 文件 ID 列表

    Returns:
        str: 所有文件内容的拼接
    """
    if not file_ids:
        return ""

    contents = []
    for file_id in file_ids:
        # 查找匹配的文件
        matching_files = list(UPLOAD_DIR.glob(f"{file_id}.*"))
        if not matching_files:
            continue

        file_path = matching_files[0]

        # 根据文件类型读取内容
        try:
            if file_path.suffix.lower() in ('.txt', '.md', '.py', '.js', '.html', '.css', '.json', '.xml', '.csv'):
                content = file_path.read_text(encoding='utf-8', errors='ignore')
                contents.append(f"[文件: {file_path.name}]\n{content}")
            elif file_path.suffix.lower() == '.pdf':
                # PDF 文件需要额外处理，这里简单提示
                contents.append(f"[文件: {file_path.name}] (PDF 文件，需要专门的解析器)")
            elif file_path.suffix.lower() in ('.jpg', '.jpeg', '.png', '.gif', '.webp'):
                # 图片文件，提示用户描述内容
                contents.append(f"[图片: {file_path.name}] (图片已上传，请根据用户问题分析)")
            else:
                contents.append(f"[文件: {file_path.name}] (不支持读取此格式)")
        except Exception:
            contents.append(f"[文件: {file_path.name}] (读取失败)")

    return "\n\n".join(contents)
