"""应用配置"""
import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "AI Gateway"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # 数据库
    DATABASE_URL: str = "sqlite+aiosqlite:///./ai_gateway.db"

    # 加密密钥（用于 API Key 加密存储）
    ENCRYPTION_KEY: str = "ai-gateway-default-encryption-key-change-in-production"

    # 敏感词
    SENSITIVE_WORDS: list[str] = ["违禁品", "暴恐", "仇恨言论"]

    # 管理员
    ADMIN_EMAIL: str = "admin@aigateway.com"
    ADMIN_PASSWORD: str = "admin123"

    # 限流
    DEFAULT_RATE_LIMIT: int = 100  # 每分钟
    DEFAULT_QUOTA: int = 1000000  # 每月 token 上限

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
