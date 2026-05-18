"""OpenAI 兼容适配器（适用于 OpenAI / DeepSeek / 智谱 / Moonshot / 百川 / MiniMax / 通义千问 / Ollama）"""
import json
import uuid
from typing import AsyncIterator

from app.adapters.base import BaseAdapter
from app.schemas import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatCompletionChoice,
    CompletionChoice,
    CompletionRequest,
    CompletionResponse,
    CompletionUsage,
    EmbeddingItem,
    EmbeddingRequest,
    EmbeddingResponse,
    EmbeddingUsage,
    ImageDataItem,
    ImageGenerationRequest,
    ImageGenerationResponse,
    Message,
    Usage,
)


class OpenAIAdapter(BaseAdapter):
    """OpenAI 兼容 API 适配器"""

    def _build_headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

    def _build_payload(self, request: ChatCompletionRequest) -> dict:
        payload: dict = {
            "model": request.model,
            "messages": [m.model_dump() for m in request.messages],
        }
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.top_p is not None:
            payload["top_p"] = request.top_p
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
        if request.stop is not None:
            payload["stop"] = request.stop
        if request.stream:
            payload["stream"] = True
        return payload

    async def chat_completion(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        payload = self._build_payload(request)
        payload["stream"] = False

        resp = await self.client.post(
            f"{self.api_endpoint}/v1/chat/completions",
            headers=self._build_headers(),
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

        return ChatCompletionResponse(
            id=data.get("id", f"chatcmpl-{uuid.uuid4().hex[:12]}"),
            created=data.get("created", 0),
            model=data.get("model", request.model),
            choices=[
                ChatCompletionChoice(
                    index=c.get("index", 0),
                    message=Message(**c["message"]),
                    finish_reason=c.get("finish_reason"),
                )
                for c in data.get("choices", [])
            ],
            usage=Usage(**data.get("usage", {})),
        )

    async def chat_completion_stream(self, request: ChatCompletionRequest) -> AsyncIterator[str]:
        payload = self._build_payload(request)
        payload["stream"] = True

        async with self.client.stream(
            "POST",
            f"{self.api_endpoint}/v1/chat/completions",
            headers=self._build_headers(),
            json=payload,
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    yield line + "\n\n"
                    if line.strip() == "data: [DONE]":
                        break

    # // AIGC START
    async def completion(self, request: CompletionRequest) -> CompletionResponse:
        payload: dict = {
            "model": request.model,
            "prompt": request.prompt,
            "stream": False,
        }
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.top_p is not None:
            payload["top_p"] = request.top_p
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
        if request.stop is not None:
            payload["stop"] = request.stop

        resp = await self.client.post(
            f"{self.api_endpoint}/v1/completions",
            headers=self._build_headers(),
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

        return CompletionResponse(
            id=data.get("id", f"cmpl-{uuid.uuid4().hex[:12]}"),
            created=data.get("created", 0),
            model=data.get("model", request.model),
            choices=[
                CompletionChoice(
                    text=choice.get("text", ""),
                    index=choice.get("index", 0),
                    finish_reason=choice.get("finish_reason"),
                )
                for choice in data.get("choices", [])
            ],
            usage=CompletionUsage(**data.get("usage", {})),
        )

    async def completion_stream(self, request: CompletionRequest) -> AsyncIterator[str]:
        payload: dict = {
            "model": request.model,
            "prompt": request.prompt,
            "stream": True,
        }
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.top_p is not None:
            payload["top_p"] = request.top_p
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
        if request.stop is not None:
            payload["stop"] = request.stop

        async with self.client.stream(
            "POST",
            f"{self.api_endpoint}/v1/completions",
            headers=self._build_headers(),
            json=payload,
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    yield line + "\n\n"
                    if line.strip() == "data: [DONE]":
                        break

    async def embeddings(self, request: EmbeddingRequest) -> EmbeddingResponse:
        resp = await self.client.post(
            f"{self.api_endpoint}/v1/embeddings",
            headers=self._build_headers(),
            json=request.model_dump(),
        )
        resp.raise_for_status()
        data = resp.json()
        return EmbeddingResponse(
            object=data.get("object", "list"),
            model=data.get("model", request.model),
            data=[
                EmbeddingItem(
                    index=item.get("index", 0),
                    embedding=item.get("embedding", []),
                )
                for item in data.get("data", [])
            ],
            usage=EmbeddingUsage(**data.get("usage", {})),
        )

    async def image_generation(self, request: ImageGenerationRequest) -> ImageGenerationResponse:
        resp = await self.client.post(
            f"{self.api_endpoint}/v1/images/generations",
            headers=self._build_headers(),
            json=request.model_dump(),
        )
        resp.raise_for_status()
        data = resp.json()
        return ImageGenerationResponse(
            created=data.get("created", 0),
            data=[
                ImageDataItem(
                    url=item.get("url"),
                    b64_json=item.get("b64_json"),
                    revised_prompt=item.get("revised_prompt"),
                )
                for item in data.get("data", [])
            ],
        )
    # // AIGC END
