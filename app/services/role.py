"""角色管理服务"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from app.config import settings
from app.models.role import Role, RoleCreate, RoleUpdate


class RoleService:
    """角色管理服务"""

    def __init__(self):
        self._roles_file = settings.ROLES_FILE
        self._roles: dict[str, Role] = {}
        self._load_roles()

    def _load_roles(self) -> None:
        """从文件加载角色"""
        if self._roles_file.exists():
            try:
                with open(self._roles_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for role_data in data:
                        role = Role(**role_data)
                        self._roles[role.id] = role
            except (json.JSONDecodeError, Exception):
                self._roles = {}

    def _save_roles(self) -> None:
        """保存角色到文件"""
        # 确保目录存在
        self._roles_file.parent.mkdir(parents=True, exist_ok=True)

        data = [role.model_dump(mode="json") for role in self._roles.values()]
        with open(self._roles_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def list_roles(self) -> List[Role]:
        """获取所有角色列表"""
        return list(self._roles.values())

    def get_role(self, role_id: str) -> Optional[Role]:
        """获取单个角色"""
        return self._roles.get(role_id)

    def create_role(self, role_create: RoleCreate) -> Role:
        """创建角色"""
        role_id = f"role_{uuid.uuid4().hex[:8]}"
        now = datetime.now()

        role = Role(
            id=role_id,
            name=role_create.name,
            description=role_create.description,
            system_prompt=role_create.system_prompt,
            tools=role_create.tools,
            model=role_create.model,
            created_at=now,
            updated_at=now,
        )

        self._roles[role_id] = role
        self._save_roles()
        return role

    def update_role(self, role_id: str, role_update: RoleUpdate) -> Optional[Role]:
        """更新角色"""
        role = self._roles.get(role_id)
        if not role:
            return None

        update_data = role_update.model_dump(exclude_unset=True)
        if not update_data:
            return role

        # 更新字段
        for field, value in update_data.items():
            setattr(role, field, value)

        role.updated_at = datetime.now()
        self._save_roles()
        return role

    def delete_role(self, role_id: str) -> bool:
        """删除角色"""
        if role_id not in self._roles:
            return False

        del self._roles[role_id]
        self._save_roles()
        return True


# 全局角色服务实例
role_service = RoleService()
