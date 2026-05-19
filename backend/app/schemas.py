"""Pydantic 请求/响应模型"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ── 通用 ──────────────────────────────────────────────

class Message(BaseModel):
    role: str
    content: Any  # str | list (多模态)

class ChatCompletionRequest(BaseModel):
    model: str
    messages: list[Message]
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    max_tokens: Optional[int] = None
    stream: bool = False
    stop: Optional[list[str] | str] = None
    presence_penalty: Optional[float] = None
    frequency_penalty: Optional[float] = None
    user: Optional[str] = None

class ChatCompletionChoice(BaseModel):
    index: int = 0
    message: Message
    finish_reason: Optional[str] = "stop"

class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: list[ChatCompletionChoice]
    usage: Usage = Usage()



class CompletionRequest(BaseModel):
    model: str
    prompt: str | list[str]
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    max_tokens: Optional[int] = None
    stream: bool = False
    stop: Optional[list[str] | str] = None
    user: Optional[str] = None


class CompletionChoice(BaseModel):
    text: str
    index: int = 0
    finish_reason: Optional[str] = "stop"


class CompletionUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class CompletionResponse(BaseModel):
    id: str
    object: str = "text_completion"
    created: int
    model: str
    choices: list[CompletionChoice]
    usage: CompletionUsage = CompletionUsage()


class EmbeddingRequest(BaseModel):
    model: str
    input: str | list[str]
    user: Optional[str] = None


class EmbeddingItem(BaseModel):
    object: str = "embedding"
    index: int
    embedding: list[float]


class EmbeddingUsage(BaseModel):
    prompt_tokens: int = 0
    total_tokens: int = 0


class EmbeddingResponse(BaseModel):
    object: str = "list"
    data: list[EmbeddingItem]
    model: str
    usage: EmbeddingUsage = EmbeddingUsage()


class ImageGenerationRequest(BaseModel):
    prompt: str
    model: Optional[str] = "gpt-image-1"
    n: int = 1
    size: str = "1024x1024"
    response_format: str = "url"
    user: Optional[str] = None


class ImageDataItem(BaseModel):
    url: Optional[str] = None
    b64_json: Optional[str] = None
    revised_prompt: Optional[str] = None


class ImageGenerationResponse(BaseModel):
    created: int
    data: list[ImageDataItem]



class AnthropicTextBlock(BaseModel):
    type: str = "text"
    text: str


class AnthropicInputMessage(BaseModel):
    role: str
    content: str | list[AnthropicTextBlock]


class AnthropicMessagesRequest(BaseModel):
    model: str
    messages: list[AnthropicInputMessage]
    system: Optional[str | list[AnthropicTextBlock]] = None
    max_tokens: int = 1024
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    stream: bool = False


class AnthropicUsageResponse(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0


class AnthropicMessagesResponse(BaseModel):
    id: str
    type: str = "message"
    role: str = "assistant"
    content: list[AnthropicTextBlock]
    model: str
    stop_reason: Optional[str] = "end_turn"
    stop_sequence: Optional[str] = None
    usage: AnthropicUsageResponse = AnthropicUsageResponse()



class ModelInfo(BaseModel):
    id: str
    object: str = "model"
    created: int = 0
    owned_by: str = ""

class ModelListResponse(BaseModel):
    object: str = "list"
    data: list[ModelInfo]


# ── 管理后台 ──────────────────────────────────────────

class ModelCreate(BaseModel):
    name: str
    display_name: str
    provider: str
    api_type: str = "openai"
    api_endpoint: str
    api_key: str = ""
    capabilities: list[str] = ["chat"]
    price_input: float = 0.0
    price_output: float = 0.0
    enabled: bool = True

class ModelUpdate(BaseModel):
    display_name: Optional[str] = None
    api_endpoint: Optional[str] = None
    api_key: Optional[str] = None
    capabilities: Optional[list[str]] = None
    price_input: Optional[float] = None
    price_output: Optional[float] = None
    enabled: Optional[bool] = None

class ModelResponse(BaseModel):
    id: str
    name: str
    display_name: str
    provider: str
    api_type: str
    api_endpoint: str
    capabilities: list[str]
    price_input: float
    price_output: float
    enabled: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class APIKeyCreate(BaseModel):
    name: str
    user_id: str = "default"
    permissions: list[str] = []
    rate_limit: int = 100
    quota: int = 1000000
    expires_at: Optional[datetime] = None

class APIKeyResponse(BaseModel):
    id: str
    key_prefix: str
    name: str
    user_id: str
    permissions: list[str]
    rate_limit: int
    quota: int
    quota_used: int
    expires_at: Optional[datetime]
    enabled: bool
    created_at: Optional[datetime]
    last_used_at: Optional[datetime]

    model_config = {"from_attributes": True}

class APIKeyCreateResponse(APIKeyResponse):
    key: str  # 完整 key，仅创建时返回



class UpstreamAccountCreate(BaseModel):
    name: str
    user_id: str = "default"
    provider: str = "OpenAI"
    api_type: str = "openai"
    base_url: str
    api_key: str
    supported_models: list[str] = []
    priority: int = 0
    enabled: bool = True


class UpstreamAccountUpdate(BaseModel):
    name: Optional[str] = None
    user_id: Optional[str] = None
    provider: Optional[str] = None
    api_type: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    supported_models: Optional[list[str]] = None
    priority: Optional[int] = None
    enabled: Optional[bool] = None
    balance_status: Optional[str] = None


class UpstreamAccountResponse(BaseModel):
    id: str
    name: str
    user_id: str
    provider: str
    api_type: str
    base_url: str
    api_key_prefix: str
    supported_models: list[str]
    priority: int
    enabled: bool
    balance_status: str
    last_balance_error: Optional[str] = None
    last_balance_error_at: Optional[datetime] = None
    last_used_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class BatchActionResponse(BaseModel):
    updated_count: int = 0
    detail: str



class RouteCreate(BaseModel):
    name: str
    match_model: str
    strategy: str = "fallback"
    targets: list[dict] = []
    fallback_targets: list[dict] = []
    enabled: bool = True
    priority: int = 0

class RouteUpdate(BaseModel):
    name: Optional[str] = None
    strategy: Optional[str] = None
    targets: Optional[list[dict]] = None
    fallback_targets: Optional[list[dict]] = None
    enabled: Optional[bool] = None
    priority: Optional[int] = None

class RouteResponse(BaseModel):
    id: str
    name: str
    match_model: str
    strategy: str
    targets: list[dict]
    fallback_targets: list[dict]
    enabled: bool
    priority: int
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class UsageResponse(BaseModel):
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost: float = 0.0
    total_requests: int = 0

class DailyUsageResponse(BaseModel):
    date: str
    input_tokens: int
    output_tokens: int
    cost: float
    requests: int

class ModelUsageResponse(BaseModel):
    model: str
    provider: str
    input_tokens: int
    output_tokens: int
    cost: float
    requests: int


class AuditLogResponse(BaseModel):
    id: str
    request_id: str
    model: str
    provider: str
    status_code: int
    input_tokens: int
    output_tokens: int
    latency_ms: float
    cost: float
    error_message: Optional[str]
    created_at: Optional[datetime]

    model_config = {"from_attributes": True}


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    models_count: int
    active_keys: int
    uptime: float



class MonitoringSummaryResponse(BaseModel):
    window_minutes: int
    total_requests: int = 0
    success_requests: int = 0
    error_requests: int = 0
    error_rate: float = 0.0
    qps: float = 0.0
    p50_latency_ms: float = 0.0
    p90_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    avg_latency_ms: float = 0.0


class MonitoringAvailabilityResponse(BaseModel):
    model: str
    provider: str
    requests: int = 0
    success_rate: float = 0.0
    avg_latency_ms: float = 0.0


class MonitoringTrendPointResponse(BaseModel):
    time: str
    requests: int = 0
    errors: int = 0
    avg_latency_ms: float = 0.0


class MonitoringStatsResponse(BaseModel):
    summary: MonitoringSummaryResponse
    availability: list[MonitoringAvailabilityResponse] = Field(default_factory=list)
    trends: list[MonitoringTrendPointResponse] = Field(default_factory=list)


class SystemSettingsResponse(BaseModel):
    id: str
    app_name: str
    default_rate_limit: int
    default_quota: int
    cost_alert_threshold: float
    audit_log_retention_days: int
    allowed_origins: list[str]
    maintenance_mode: bool
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class SystemSettingsUpdate(BaseModel):
    app_name: Optional[str] = None
    default_rate_limit: Optional[int] = Field(default=None, ge=1)
    default_quota: Optional[int] = Field(default=None, ge=1)
    cost_alert_threshold: Optional[float] = Field(default=None, ge=0)
    audit_log_retention_days: Optional[int] = Field(default=None, ge=1)
    allowed_origins: Optional[list[str]] = None
    maintenance_mode: Optional[bool] = None



class AdminLoginRequest(BaseModel):
    email: str
    password: str

class AdminLoginResponse(BaseModel):
    token: str
    email: str
