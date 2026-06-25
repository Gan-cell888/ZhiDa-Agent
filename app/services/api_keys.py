"""API Key 安全存储服务"""

import json
from pathlib import Path
from typing import Optional

from app.config import settings


class APIKeyService:
    """API Key 安全存储服务"""

    def __init__(self):
        self._keys_file = settings.DATA_DIR / "api_keys.json"
        self._keys: dict = {}
        self._load_keys()

    def _load_keys(self) -> None:
        """从文件加载 API Keys"""
        if self._keys_file.exists():
            try:
                with open(self._keys_file, "r", encoding="utf-8") as f:
                    self._keys = json.load(f)
            except (json.JSONDecodeError, Exception):
                self._keys = {}

    def _save_keys(self) -> None:
        """保存 API Keys 到文件"""
        self._keys_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self._keys_file, "w", encoding="utf-8") as f:
            json.dump(self._keys, f, ensure_ascii=False, indent=2)

    def save_key(self, provider: str, api_key: str, base_url: str = "", model: str = "") -> None:
        """保存 API Key

        Args:
            provider: 提供商名称 (openai/claude/custom)
            api_key: API Key
            base_url: Base URL
            model: 模型名称
        """
        self._keys[provider] = {
            "api_key": api_key,
            "base_url": base_url,
            "model": model,
        }
        self._save_keys()

    def get_key(self, provider: str) -> Optional[dict]:
        """获取 API Key 配置

        Args:
            provider: 提供商名称

        Returns:
            dict: 包含 api_key, base_url, model 的配置
        """
        return self._keys.get(provider)

    def get_masked_key(self, provider: str) -> Optional[dict]:
        """获取掩码后的 API Key 配置

        Args:
            provider: 提供商名称

        Returns:
            dict: 包含掩码 api_key, base_url, model 的配置
        """
        config = self._keys.get(provider)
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
