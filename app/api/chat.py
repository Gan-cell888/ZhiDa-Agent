"""对话 API 路由"""

import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.ai.base import AIMessage
from app.config import settings
from app.models.conversation import (
    ChatRequest,
    ChatResponse,
    MessageRole,
)
from app.services import conversation as conversation_module
from app.services import decision as decision_module
from app.services import role as role_module
from app.services.tool_manager import setup_default_tools

router = APIRouter(prefix="/api", tags=["chat"])

# 上传文件目录
UPLOAD_DIR = settings.DATA_DIR / "uploads"

# 文件 ID 格式校验（防止 glob 注入）
FILE_ID_PATTERN = re.compile(r"^file_[0-9a-f]{8}$")

# 流式响应分块大小（适配器不支持流式时的退化策略）
CHUNK_SIZE = 24


def _sse(data: dict) -> str:
    """构造 SSE 事件"""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def _ensure_tools_registered() -> None:
    """确保内置工具已注册（幂等）"""
    from app.services.tool_manager import tool_manager

    if "legal_database" not in tool_manager.list_tools():
        setup_default_tools()


def _read_uploaded_files(files: List[str]) -> str:
    """读取上传的文件内容"""
    contents = []
    for file_id in files:
        # 校验文件 ID 格式，防止路径遍历 / glob 注入
        if not FILE_ID_PATTERN.match(file_id):
            contents.append(f"[文件 {file_id}: 无效的文件 ID]")
            continue

        # 查找文件（上传的文件可能有不同扩展名）
        for file_path in UPLOAD_DIR.glob(f"{file_id}.*"):
            if file_path.suffix == ".docx":
                content = _read_docx(file_path)
            elif file_path.suffix in [".txt", ".md", ".py", ".json", ".csv", ".html", ".css", ".js"]:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            elif file_path.suffix in [".png", ".jpg", ".jpeg", ".gif", ".webp"]:
                content = f"[图片: {file_path.name}]"
            elif file_path.suffix == ".pdf":
                content = f"[PDF: {file_path.name}]"
            else:
                content = f"[无法读取的文件: {file_path.name}]"

            contents.append(f"[文件: {file_path.name}]\n{content}")
            break
        else:
            contents.append(f"[文件 {file_id}: 未找到]")
    return "\n\n".join(contents)


def _read_docx(file_path: Path) -> str:
    """使用标准库读取 docx 文本内容（docx 是 zip + XML）"""
    try:
        with zipfile.ZipFile(file_path) as zf:
            xml_bytes = zf.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError, OSError) as e:
        return f"[无法读取 docx: {e}]"

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as e:
        return f"[docx 解析失败: {e}]"

    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paragraphs = []
    for p in root.iter(f"{ns}p"):
        texts = [t.text or "" for t in p.iter(f"{ns}t")]
        paragraphs.append("".join(texts))
    return "\n".join(paragraphs)


async def _prepare_chat(request: ChatRequest):
    """校验请求并准备对话上下文

    Returns:
        (role, conversation, question, full_message, history, available_tools, user_message_id)
    """
    if not decision_module.decision_engine:
        raise HTTPException(
            status_code=500,
            detail="请先在设置中配置 AI API",
        )

    role = role_module.role_service.get_role(request.role_id)
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")

    # 获取或创建对话
    if request.conversation_id:
        conversation = await conversation_module.conversation_service.get_conversation(
            request.conversation_id
        )
        if not conversation:
            raise HTTPException(status_code=404, detail="对话不存在")
    else:
        if request.regenerate:
            raise HTTPException(status_code=400, detail="重新生成需要指定对话 ID")
        conversation = await conversation_module.conversation_service.create_conversation(
            request.role_id
        )

    if request.regenerate:
        # 重新生成：移除上一条助手消息，复用最后一条用户消息，不重复写入
        await conversation_module.conversation_service.delete_last_assistant_message(
            conversation.id
        )
        conversation = await conversation_module.conversation_service.get_conversation(
            conversation.id
        )
        if not conversation.messages or conversation.messages[-1].role != MessageRole.USER:
            raise HTTPException(status_code=400, detail="没有可重新生成的内容")
        history = conversation.messages[:-1]
        question = conversation.messages[-1].content
        user_message_id = conversation.messages[-1].id
    else:
        history = conversation.messages
        question = request.message
        # 保存用户消息
        user_msg = await conversation_module.conversation_service.add_message(
            conversation.id,
            MessageRole.USER,
            request.message,
        )
        user_message_id = user_msg.id

    # 处理附件内容
    file_contents = _read_uploaded_files(request.files)
    full_message = question
    if file_contents:
        full_message = f"{question}\n\n--- 附件内容 ---\n{file_contents}"

    # 构建可用工具列表
    available_tools = list(role.tools)
    if request.use_web_search and "web_search" not in available_tools:
        available_tools.append("web_search")

    _ensure_tools_registered()

    # 转换对话历史为 AI 消息
    history_msgs = [
        AIMessage(role=m.role.value, content=m.content)
        for m in history
        if m.role in (MessageRole.USER, MessageRole.ASSISTANT)
    ]

    return role, conversation, question, full_message, history_msgs, available_tools, user_message_id


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """发送消息给 AI"""
    role, conversation, question, full_message, history, available_tools, _ = (
        await _prepare_chat(request)
    )

    engine = decision_module.decision_engine
    tools_used = []

    if available_tools:
        # 分析用户问题，决定是否需要工具
        decision = await engine.analyze(
            question=full_message,
            system_prompt=role.system_prompt,
            available_tools=available_tools,
            history=history,
        )

        if decision.get("need_tool"):
            tool_calls = decision.get("tool_calls", [])
            answer = await engine.execute_with_tools(
                question=full_message,
                tool_calls=tool_calls,
                system_prompt=role.system_prompt,
                history=history,
                allowed_tools=available_tools,
            )
            tools_used = [tc.get("name", "") for tc in tool_calls]
        else:
            answer = decision.get("answer", "")
    else:
        # 没有工具可调用，直接回答（带对话历史）
        answer = await engine.answer(
            question=full_message,
            system_prompt=role.system_prompt,
            history=history,
        )

    # 保存助手消息
    assistant_msg = await conversation_module.conversation_service.add_message(
        conversation.id,
        MessageRole.ASSISTANT,
        answer,
    )

    return ChatResponse(
        answer=answer,
        conversation_id=conversation.id,
        tools_used=tools_used,
        message_id=assistant_msg.id,
    )


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """流式发送消息给 AI（SSE）"""
    role, conversation, question, full_message, history, available_tools, user_message_id = (
        await _prepare_chat(request)
    )

    engine = decision_module.decision_engine

    async def generate():
        answer_parts: List[str] = []
        try:
            yield _sse({
                "type": "meta",
                "conversation_id": conversation.id,
                "user_message_id": user_message_id,
            })

            tools_used = []
            chunk_stream = None

            if available_tools:
                decision = await engine.analyze(
                    question=full_message,
                    system_prompt=role.system_prompt,
                    available_tools=available_tools,
                    history=history,
                )

                if decision.get("need_tool"):
                    tool_calls = decision.get("tool_calls", [])
                    tools_used = [tc.get("name", "") for tc in tool_calls]
                    tool_results = await engine.run_tools(
                        tool_calls, allowed_tools=available_tools
                    )
                    chunk_stream = engine.stream_answer(
                        question=full_message,
                        system_prompt=role.system_prompt,
                        history=history,
                        tool_results=tool_results,
                    )
                else:
                    # 决策时已生成回答，分段快速发送
                    answer_text = decision.get("answer", "")

                    async def chunk_stream(answer_text=answer_text):
                        for i in range(0, len(answer_text), CHUNK_SIZE):
                            yield answer_text[i:i + CHUNK_SIZE]

            else:
                chunk_stream = engine.stream_answer(
                    question=full_message,
                    system_prompt=role.system_prompt,
                    history=history,
                )

            yield _sse({"type": "tools", "tools_used": tools_used})

            async for chunk in chunk_stream:
                answer_parts.append(chunk)
                yield _sse({"type": "content", "content": chunk})

            # 保存助手消息
            assistant_msg = await conversation_module.conversation_service.add_message(
                conversation.id,
                MessageRole.ASSISTANT,
                "".join(answer_parts),
            )

            yield _sse({
                "type": "final",
                "message_id": assistant_msg.id,
            })
        except Exception as e:
            yield _sse({"type": "error", "message": str(e)[:200]})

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


@router.delete("/conversations/{conversation_id}/messages/{message_id}", status_code=204)
async def delete_message(conversation_id: str, message_id: str):
    """删除单条消息"""
    deleted = await conversation_module.conversation_service.delete_message(
        conversation_id, message_id
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="消息不存在")


@router.get("/conversations")
async def list_conversations(role_id: str = None):
    """获取对话列表"""
    conversations = await conversation_module.conversation_service.list_conversations(
        role_id
    )
    return [conv.model_dump(mode="json") for conv in conversations]


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """获取对话详情"""
    conversation = await conversation_module.conversation_service.get_conversation(
        conversation_id
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="对话不存在")
    return {
        "id": conversation.id,
        "role_id": conversation.role_id,
        "messages": [
            {
                "id": msg.id,
                "role": msg.role.value,
                "content": msg.content,
                "tool_calls": msg.tool_calls,
                "created_at": msg.created_at.isoformat(),
            }
            for msg in conversation.messages
        ],
        "created_at": conversation.created_at.isoformat(),
        "updated_at": conversation.updated_at.isoformat(),
    }


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: str):
    """删除对话"""
    deleted = await conversation_module.conversation_service.delete_conversation(
        conversation_id
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="对话不存在")
