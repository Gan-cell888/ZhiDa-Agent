"""对话管理服务"""

import json
import uuid
from datetime import datetime
from typing import List, Optional

import aiosqlite

from app.config import settings
from app.models.conversation import Conversation, Message, MessageRole


class ConversationService:
    """对话管理服务"""

    def __init__(self):
        self._db_path = settings.CONVERSATIONS_DB

    async def init_db(self) -> None:
        """初始化数据库"""
        # 确保目录存在
        self._db_path.parent.mkdir(parents=True, exist_ok=True)

        async with aiosqlite.connect(str(self._db_path)) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    role_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_calls TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
                )
            """)
            await db.commit()

    async def create_conversation(self, role_id: str) -> Conversation:
        """创建对话"""
        conv_id = f"conv_{uuid.uuid4().hex[:8]}"
        now = datetime.now()

        async with aiosqlite.connect(str(self._db_path)) as db:
            await db.execute(
                "INSERT INTO conversations (id, role_id, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (conv_id, role_id, now.isoformat(), now.isoformat()),
            )
            await db.commit()

        return Conversation(
            id=conv_id,
            role_id=role_id,
            messages=[],
            created_at=now,
            updated_at=now,
        )

    async def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """获取对话"""
        async with aiosqlite.connect(str(self._db_path)) as db:
            db.row_factory = aiosqlite.Row

            # 获取对话
            cursor = await db.execute(
                "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
            )
            conv_row = await cursor.fetchone()

            if not conv_row:
                return None

            # 获取消息
            cursor = await db.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at",
                (conversation_id,),
            )
            message_rows = await cursor.fetchall()

            messages = []
            for row in message_rows:
                tool_calls = None
                if row["tool_calls"]:
                    tool_calls = json.loads(row["tool_calls"])

                messages.append(
                    Message(
                        id=row["id"],
                        role=MessageRole(row["role"]),
                        content=row["content"],
                        tool_calls=tool_calls,
                        created_at=datetime.fromisoformat(row["created_at"]),
                    )
                )

            return Conversation(
                id=conv_row["id"],
                role_id=conv_row["role_id"],
                messages=messages,
                created_at=datetime.fromisoformat(conv_row["created_at"]),
                updated_at=datetime.fromisoformat(conv_row["updated_at"]),
            )

    async def add_message(
        self,
        conversation_id: str,
        role: MessageRole,
        content: str,
        tool_calls: Optional[List[dict]] = None,
    ) -> Message:
        """添加消息"""
        msg_id = f"msg_{uuid.uuid4().hex[:8]}"
        now = datetime.now()

        tool_calls_json = None
        if tool_calls:
            tool_calls_json = json.dumps(tool_calls, ensure_ascii=False)

        async with aiosqlite.connect(str(self._db_path)) as db:
            await db.execute(
                "INSERT INTO messages (id, conversation_id, role, content, tool_calls, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (msg_id, conversation_id, role.value, content, tool_calls_json, now.isoformat()),
            )
            await db.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now.isoformat(), conversation_id),
            )
            await db.commit()

        return Message(
            id=msg_id,
            role=role,
            content=content,
            tool_calls=tool_calls,
            created_at=now,
        )

    async def list_conversations(self, limit: int = 50) -> List[Conversation]:
        """获取对话列表"""
        async with aiosqlite.connect(str(self._db_path)) as db:
            db.row_factory = aiosqlite.Row

            cursor = await db.execute(
                "SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            )
            rows = await cursor.fetchall()

            conversations = []
            for row in rows:
                conv = await self.get_conversation(row["id"])
                if conv:
                    conversations.append(conv)

            return conversations

    async def delete_conversation(self, conversation_id: str) -> bool:
        """删除对话"""
        async with aiosqlite.connect(str(self._db_path)) as db:
            # 先删除消息
            await db.execute(
                "DELETE FROM messages WHERE conversation_id = ?",
                (conversation_id,),
            )
            # 再删除对话
            cursor = await db.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )
            await db.commit()
            return cursor.rowcount > 0

    async def delete_all_conversations(self) -> int:
        """删除所有对话，返回删除的对话数量"""
        async with aiosqlite.connect(str(self._db_path)) as db:
            # 先删除所有消息
            await db.execute("DELETE FROM messages")
            # 再删除所有对话
            cursor = await db.execute("DELETE FROM conversations")
            await db.commit()
            return cursor.rowcount


# 全局对话服务实例
conversation_service = ConversationService()
