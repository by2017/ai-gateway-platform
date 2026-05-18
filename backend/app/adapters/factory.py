"""适配器工厂"""
from app.adapters.base import BaseAdapter
from app.adapters.openai_adapter import OpenAIAdapter
from app.adapters.anthropic_adapter import AnthropicAdapter
from app.adapters.gemini_adapter import GeminiAdapter


ADAPTER_MAP: dict[str, type[BaseAdapter]] = {
    "openai": OpenAIAdapter,
    "anthropic": AnthropicAdapter,
    "google": GeminiAdapter,
    # 以下厂商使用 OpenAI 兼容协议
    "deepseek": OpenAIAdapter,
    "zhipu": OpenAIAdapter,
    "moonshot": OpenAIAdapter,
    "baichuan": OpenAIAdapter,
    "minimax": OpenAIAdapter,
    "qwen": OpenAIAdapter,
    "baidu": OpenAIAdapter,
    "xunfei": OpenAIAdapter,
    "ollama": OpenAIAdapter,
}


def get_adapter(api_type: str, api_endpoint: str, api_key: str) -> BaseAdapter:
    adapter_cls = ADAPTER_MAP.get(api_type, OpenAIAdapter)
    return adapter_cls(api_endpoint=api_endpoint, api_key=api_key)
