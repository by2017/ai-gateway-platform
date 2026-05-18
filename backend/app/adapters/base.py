"""模型适配器基类"""
from abc import ABC, abstractmethod
from typing import AsyncIterator

import httpx

from app.schemas import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    CompletionRequest,
    CompletionResponse,
    EmbeddingRequest,
    EmbeddingResponse,
    ImageGenerationRequest,
    ImageGenerationResponse,
)


class BaseAdapter(ABC):
    """所有模型适配器的基类"""

    def __init__(self, api_endpoint: str, api_key: str):
        self.api_endpoint = api_endpoint.rstrip("/")
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=120.0)

    async def close(self):
        await self.client.aclose()

    @abstractmethod
    async def chat_completion(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        ...

    @abstractmethod
    async def chat_completion_stream(self, request: ChatCompletionRequest) -> AsyncIterator[str]:
        ...

    # // AIGC START
    @abstractmethod
    async def completion(self, request: CompletionRequest) -> CompletionResponse:
        ...

    @abstractmethod
    async def completion_stream(self, request: CompletionRequest) -> AsyncIterator[str]:
        ...

    @abstractmethod
    async def embeddings(self, request: EmbeddingRequest) -> EmbeddingResponse:
        ...

    @abstractmethod
    async def image_generation(self, request: ImageGenerationRequest) -> ImageGenerationResponse:
        ...
    # // AIGC END

    def _build_headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
