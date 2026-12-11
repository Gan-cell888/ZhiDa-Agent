"""API Key 加密存储测试"""

import json

from app.services.api_keys import APIKeyService


def make_service(tmp_path):
    """创建使用临时目录的服务实例"""
    return APIKeyService(keys_file=tmp_path / "api_keys.json")


def test_save_and_get_key_roundtrip(tmp_path):
    """保存后读取应返回原始 API Key"""
    service = make_service(tmp_path)
    service.save_key("openai", "sk-secret-1234567890", base_url="https://api.openai.com/v1", model="gpt-4")

    config = service.get_key("openai")
    assert config["api_key"] == "sk-secret-1234567890"
    assert config["base_url"] == "https://api.openai.com/v1"
    assert config["model"] == "gpt-4"


def test_stored_file_not_plaintext(tmp_path):
    """磁盘上不应出现 API Key 明文"""
    service = make_service(tmp_path)
    service.save_key("openai", "sk-plaintext-should-not-appear")

    raw = (tmp_path / "api_keys.json").read_text(encoding="utf-8")
    assert "sk-plaintext-should-not-appear" not in raw

    # 加密密钥文件已生成
    assert (tmp_path / ".secret_key").exists()


def test_legacy_plaintext_still_readable(tmp_path):
    """兼容旧版明文记录"""
    keys_file = tmp_path / "api_keys.json"
    keys_file.write_text(
        json.dumps({"openai": {"api_key": "sk-legacy-plaintext", "base_url": "", "model": ""}}),
        encoding="utf-8",
    )

    service = APIKeyService(keys_file=keys_file)
    config = service.get_key("openai")
    assert config["api_key"] == "sk-legacy-plaintext"

    # 重新保存后自动加密迁移
    service.save_key("openai", "sk-legacy-plaintext")
    raw = keys_file.read_text(encoding="utf-8")
    assert "sk-legacy-plaintext" not in raw


def test_get_masked_key(tmp_path):
    """掩码接口不回显完整 Key"""
    service = make_service(tmp_path)
    service.save_key("openai", "sk-secret-1234567890")

    masked = service.get_masked_key("openai")
    assert masked["api_key"] == "sk-s****7890"
    assert "sk-secret-1234567890" not in json.dumps(masked)


def test_delete_key(tmp_path):
    """删除 Key"""
    service = make_service(tmp_path)
    service.save_key("claude", "sk-ant-1234567890")

    assert service.delete_key("claude") is True
    assert service.get_key("claude") is None
    assert service.delete_key("claude") is False


def test_list_providers(tmp_path):
    """列出已配置的提供商"""
    service = make_service(tmp_path)
    service.save_key("openai", "sk-1")
    service.save_key("claude", "sk-2")

    assert set(service.list_providers()) == {"openai", "claude"}
