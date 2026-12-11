"""API Key 安全存储服务（API Key 加密落盘）"""

import json
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


class APIKeyService:
    """API Key 安全存储服务

    API Key 使用 Fernet 对称加密后写入 api_keys.json，
    加密密钥保存在 data/.secret_key（已被 .gitignore 忽略）。
    兼容旧版明文记录：读取时解密失败则视为明文原文返回，
    下次保存时自动加密迁移。
    """

    def __init__(self, keys_file: Optional[Path] = None):
        self._keys_file = keys_file or (settings.DATA_DIR / "api_keys.json")
        self._secret_file = self._keys_file.parent / ".secret_key"
        self._keys: dict = {}
        self._fernet: Optional[Fernet] = None
        self._load_keys()

    # ---- 加密工具 ----

    def _get_fernet(self) -> Fernet:
        """获取 Fernet 实例（密钥文件不存在时自动生成）"""
        if self._fernet is None:
            self._secret_file.parent.mkdir(parents=True, exist_ok=True)
            if self._secret_file.exists():
                key = self._secret_file.read_bytes().strip()
            else:
                key = Fernet.generate_key()
                self._secret_file.write_bytes(key)
                try:
                    self._secret_file.chmod(0o600)
                except OSError:
                    # Windows 等平台可能不支持 POSIX 权限位
                    pass
            self._fernet = Fernet(key)
        return self._fernet

    def _encrypt(self, value: str) -> str:
        return self._get_fernet().encrypt(value.encode("utf-8")).decode("ascii")

    def _decrypt(self, value: str) -> str:
        try:
            return self._get_fernet().decrypt(value.encode("ascii")).decode("utf-8")
        except (InvalidToken, ValueError):
            # 兼容旧版明文存储
            return value

    # ---- 存储 ----

    def _load_keys(self) -> None:
        """从文件加载 API Keys"""
        if self._keys_file.exists():
            try:
                with open(self._keys_file, "r", encoding="utf-8") as f:
                    self._keys = json.load(f)
            except (json.JSONDecodeError, OSError):
                self._keys = {}

    def _save_keys(self) -> None:
        """保存 API Keys 到文件"""
        self._keys_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self._keys_file, "w", encoding="utf-8") as f:
            json.dump(self._keys, f, ensure_ascii=False, indent=2)

    def save_key(self, provider: str, api_key: str, base_url: str = "", model: str = "") -> None:
        """保存 API Key（加密存储）

        Args:
            provider: 提供商名称 (openai/claude/custom)
            api_key: API Key
            base_url: Base URL
            model: 模型名称
        """
        self._keys[provider] = {
            "api_key": self._encrypt(api_key),
            "base_url": base_url,
            "model": model,
        }
        self._save_keys()

    def get_key(self, provider: str) -> Optional[dict]:
        """获取 API Key 配置（返回解密后的 api_key）

        Args:
            provider: 提供商名称

        Returns:
            dict: 包含 api_key, base_url, model 的配置
        """
        config = self._keys.get(provider)
        if not config:
            return None

        return {
            "api_key": self._decrypt(config.get("api_key", "")),
            "base_url": config.get("base_url", ""),
            "model": config.get("model", ""),
        }

    def get_masked_key(self, provider: str) -> Optional[dict]:
        """获取掩码后的 API Key 配置

        Args:
            provider: 提供商名称

        Returns:
            dict: 包含掩码 api_key, base_url, model 的配置
        """
        config = self.get_key(provider)
        if not config:
            return None

        api_key = config.get("api_key", "")
        if len(api_key) > 8:
            masked_key = api_key[:4] + "****" + api_key[-4:]
        elif api_key:
            masked_key = "****"
        else:
            masked_key = ""

        return {
            "api_key": masked_key,
            "base_url": config.get("base_url", ""),
            "model": config.get("model", ""),
        }

    def delete_key(self, provider: str) -> bool:
        """删除 API Key

        Args:
            provider: 提供商名称

        Returns:
            bool: 是否删除成功
        """
        if provider in self._keys:
            del self._keys[provider]
            self._save_keys()
            return True
        return False

    def list_providers(self) -> list:
        """列出所有已配置的提供商

        Returns:
            list: 提供商列表
        """
        return list(self._keys.keys())


# 全局 API Key 服务实例
api_key_service = APIKeyService()
