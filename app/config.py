"""应用配置"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用设置"""

    # 应用信息
    APP_NAME: str = "ZhiDa-Agent"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # 数据存储路径
    DATA_DIR: Path = Path("data")
    ROLES_FILE: Path = DATA_DIR / "roles.json"
    CONVERSATIONS_DB: Path = DATA_DIR / "conversations.db"

    # AI 模型配置
    DEFAULT_AI_PROVIDER: str = "openai"  # openai / claude / custom

    # OpenAI 配置
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_DEFAULT_MODEL: str = "gpt-4"

    # Claude 配置
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_DEFAULT_MODEL: str = "claude-3-sonnet-20240229"

    # 自定义 API 配置
    CUSTOM_API_KEY: str = ""
    CUSTOM_API_BASE_URL: str = ""
    CUSTOM_API_MODEL: str = ""

    # 工具配置
    WEB_SEARCH_API_KEY: str = ""
    WEB_SEARCH_ENGINE_ID: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


# 全局设置实例
settings = Settings()
