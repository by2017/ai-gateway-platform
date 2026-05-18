"""Anthropic Claude 适配器"""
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
    EmbeddingRequest,
    EmbeddingResponse,
    ImageGenerationRequest,
    ImageGenerationResponse,
    Message,
    Usage,
)


class AnthropicAdapter(BaseAdapter):
    """Anthropic Claude API 适配器 — 将 OpenAI 格式转换为 Anthropic 格式"""

    def _build_headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

    def _convert_messages(self, messages: list[Message]) -> tuple[str, list[dict]]:
        """将 OpenAI messages 转为 Anthropic 格式，提取 system"""
        system = ""
        converted = []
        for m in messages:
            if m.role == "system":
                system = m.content if isinstance(m.content, str) else str(m.content)
            else:
                converted.append({"role": m.role, "content": m.content})
        return system, converted

    def _build_payload(self, request: ChatCompletionRequest) -> dict:
        system, messages = self._convert_messages(request.messages)
        payload: dict = {
            "model": request.model,
            "messages": messages,
            "max_tokens": request.max_tokens or 4096,
        }
        if system:
            payload["system"] = system
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.top_p is not None:
            payload["top_p"] = request.top_p
        if request.stop is not None:
            payload["stop_sequences"] = request.stop if isinstance(request.stop, list) else [request.stop]
        return payload

    async def chat_completion(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        payload = self._build_payload(request)

        resp = await self.client.post(
            f"{self.api_endpoint}/v1/messages",
            headers=self._build_headers(),
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

        content = ""
        for block in data.get("content", []):
            if block.get("type") == "text":
                content += block.get("text", "")

        usage_data = data.get("usage", {})

        return ChatCompletionResponse(
            id=data.get("id", f"msg-{uuid.uuid4().hex[:12]}"),
            created=0,
            model=data.get("model", request.model),
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=Message(role="assistant", content=content),
                    finish_reason=data.get("stop_reason", "end_turn"),
                )
            ],
            usage=Usage(
                prompt_tokens=usage_data.get("input_tokens", 0),
                completion_tokens=usage_data.get("output_tokens", 0),
                total_tokens=usage_data.get("input_tokens", 0) + usage_data.get("output_tokens", 0),
            ),
        )

    async def chat_completion_stream(self, request: ChatCompletionRequest) -> AsyncIterator[str]:
        payload = self._build_payload(request)
        payload["stream"] = True

        async with self.client.stream(
            "POST",
            f"{self.api_endpoint}/v1/messages",
            headers=self._build_headers(),
            json=payload,
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    data = json.loads(line[6:])
                    event_type = data.get("type", "")
                    if event_type == "content_block_delta":
                        delta = data.get("delta", {})
                        text = delta.get("text", "")
                        if text:
                            chunk = {
                                "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
                                "object": "chat.completion.chunk",
                                "created": 0,
                                "model": request.model,
                                "choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}],
                            }
                            yield f"data: {json.dumps(chunk)}\n\n"
                    elif event_type == "message_stop":
                        chunk = {
                            "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
                            "object": "chat.completion.chunk",
                            "created": 0,
                            "model": request.model,
                            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                        }
                        yield f"data: {json.dumps(chunk)}\n\n"
                        yield "data: [DONE]\n\n"
                        break

    # // AIGC START
    async def completion(self, request: CompletionRequest) -> CompletionResponse:
        chat_request = ChatCompletionRequest(
            model=request.model,
            messages=[Message(role="user", content=request.prompt if isinstance(request.prompt, str) else "\n".join(request.prompt))],
            temperature=request.temperature,
            top_p=request.top_p,
            max_tokens=request.max_tokens,
            stop=request.stop,
        )
        response = await self.chat_completion(chat_request)
        text = response.choices[0].message.content if response.choices else ""
        return CompletionResponse(
            id=response.id,
            created=response.created,
            model=response.model,
            choices=[CompletionChoice(text=text, index=0, finish_reason=response.choices[0].finish_reason if response.choices else "stop")],
            usage=CompletionUsage(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
                total_tokens=response.usage.total_tokens,
            ),
        )

    async def completion_stream(self, request: CompletionRequest) -> AsyncIterator[str]:
        chat_request = ChatCompletionRequest(
            model=request.model,
            messages=[Message(role="user", content=request.prompt if isinstance(request.prompt, str) else "\n".join(request.prompt))],
            temperature=request.temperature,
            top_p=request.top_p,
            max_tokens=request.max_tokens,
            stop=request.stop,
            stream=True,
        )
        async for chunk in self.chat_completion_stream(chat_request):
            yield chunk

    async def embeddings(self, request: EmbeddingRequest) -> EmbeddingResponse:
        raise NotImplementedError("Anthropic adapter does not support embeddings")

    async def image_generation(self, request: ImageGenerationRequest) -> ImageGenerationResponse:
        raise NotImplementedError("Anthropic adapter does not support image generation")
    # // AIGC END
