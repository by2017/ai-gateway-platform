"""数据模型"""
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, Integer, String, Text, JSON
)
from sqlalchemy.sql import func

from app.database import Base


def gen_uuid() -> str:
    return uuid.uuid4().hex


class Model(Base):
    """模型配置"""
    __tablename__ = "models"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    name = Column(String(128), unique=True, nullable=False, index=True)
    display_name = Column(String(256), nullable=False)
    provider = Column(String(64), nullable=False, index=True)
    api_type = Column(String(32), nullable=False, default="openai")  # openai / anthropic / google / baidu / xunfei
    api_endpoint = Column(String(512), nullable=False)
    api_key = Column(Text, nullable=True, default="")  # 厂商 API Key
    capabilities = Column(JSON, default=list)  # ["chat", "vision", "embedding", "image"]
    price_input = Column(Float, default=0.0)   # 每 1M token 输入价格（美元）
    price_output = Column(Float, default=0.0)  # 每 1M token 输出价格（美元）
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class APIKey(Base):
    """API 密钥"""
    __tablename__ = "api_keys"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    key_hash = Column(String(128), unique=True, nullable=False, index=True)
    key_prefix = Column(String(16), nullable=False)  # sk-xxxx 用于展示
    name = Column(String(128), nullable=False)
    user_id = Column(String(64), nullable=False, default="default")
    permissions = Column(JSON, default=list)  # 允许的模型列表，空=全部
    rate_limit = Column(Integer, default=100)  # 每分钟请求数
    quota = Column(Integer, default=1000000)  # 每月 token 上限
    quota_used = Column(Integer, default=0)   # 已用 token
    expires_at = Column(DateTime, nullable=True)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    last_used_at = Column(DateTime, nullable=True)


# // AIGC START
class UpstreamAccount(Base):
    """上游账号池，用于同一用户绑定多个 OpenAI/Anthropic 账号自动切换"""
    __tablename__ = "upstream_accounts"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    name = Column(String(128), nullable=False)
    user_id = Column(String(64), nullable=False, index=True, default="default")
    provider = Column(String(64), nullable=False, default="OpenAI")
    api_type = Column(String(32), nullable=False, default="openai")  # openai / anthropic
    base_url = Column(String(512), nullable=False)
    api_key_encrypted = Column(Text, nullable=False)
    api_key_prefix = Column(String(16), nullable=False)
    supported_models = Column(JSON, default=list)  # 空=该账号下全部模型
    priority = Column(Integer, default=0)
    enabled = Column(Boolean, default=True)
    balance_status = Column(String(32), default="unknown")  # unknown / available / exhausted
    last_balance_error = Column(Text, nullable=True)
    last_balance_error_at = Column(DateTime, nullable=True)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
# // AIGC END


class Route(Base):
    """路由规则"""
    __tablename__ = "routes"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    name = Column(String(128), nullable=False)
    match_model = Column(String(128), nullable=False)  # 匹配的模型名
    strategy = Column(String(32), default="fallback")  # fallback / round_robin / lowest_cost / lowest_latency
    targets = Column(JSON, default=list)  # [{"model": "gpt-4o", "provider": "openai", "weight": 80}]
    fallback_targets = Column(JSON, default=list)
    enabled = Column(Boolean, default=True)
    priority = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())


class RequestLog(Base):
    """请求日志"""
    __tablename__ = "request_logs"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    request_id = Column(String(64), nullable=False, index=True)
    api_key_id = Column(String(32), nullable=True)
    model = Column(String(128), nullable=False)
    provider = Column(String(64), nullable=False)
    status_code = Column(Integer, nullable=False)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    latency_ms = Column(Float, default=0.0)
    cost = Column(Float, default=0.0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class UsageRecord(Base):
    """用量记录"""
    __tablename__ = "usage_records"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    user_id = Column(String(64), nullable=False, default="default")
    model = Column(String(128), nullable=False)
    provider = Column(String(64), nullable=False)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    date = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD
    created_at = Column(DateTime, server_default=func.now())


# // AIGC START
class SystemSetting(Base):
    """系统设置"""
    __tablename__ = "system_settings"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    app_name = Column(String(128), nullable=False, default="AI Gateway")
    default_rate_limit = Column(Integer, nullable=False, default=100)
    default_quota = Column(Integer, nullable=False, default=1000000)
    cost_alert_threshold = Column(Float, nullable=False, default=50.0)
    audit_log_retention_days = Column(Integer, nullable=False, default=30)
    allowed_origins = Column(JSON, default=list)
    maintenance_mode = Column(Boolean, default=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
# // AIGC END
