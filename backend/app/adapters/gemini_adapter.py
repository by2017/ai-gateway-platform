"""Google Gemini 适配器"""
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


class GeminiAdapter(BaseAdapter):
    """Google Gemini API 适配器 — 将 OpenAI 格式转换为 Gemini 格式"""

    def _build_headers(self) -> dict:
        return {"Content-Type": "application/json"}

    def _convert_messages(self, messages: list[Message]) -> dict:
        """将 OpenAI messages 转为 Gemini contents 格式"""
        contents = []
        system_instruction = None

        for m in messages:
            if m.role == "system":
                system_instruction = {"parts": [{"text": m.content if isinstance(m.content, str) else str(m.content)}]}
            else:
                role = "user" if m.role == "user" else "model"
                contents.append({
                    "role": role,
                    "parts": [{"text": m.content if isinstance(m.content, str) else str(m.content)}],
                })

        result = {"contents": contents}
        if system_instruction:
            result["systemInstruction"] = system_instruction
        return result

    def _build_payload(self, request: ChatCompletionRequest) -> dict:
        converted = self._convert_messages(request.messages)
        payload: dict = {
            "contents": converted["contents"],
            "generationConfig": {},
        }
        if "systemInstruction" in converted:
            payload["systemInstruction"] = converted["systemInstruction"]
        gen_config = payload["generationConfig"]
        if request.temperature is not None:
            gen_config["temperature"] = request.temperature
        if request.top_p is not None:
            gen_config["topP"] = request.top_p
        if request.max_tokens is not None:
            gen_config["maxOutputTokens"] = request.max_tokens
        return payload

    async def chat_completion(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        payload = self._build_payload(request)

        resp = await self.client.post(
            f"{self.api_endpoint}/v1beta/models/{request.model}:generateContent?key={self.api_key}",
            headers=self._build_headers(),
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

        text = ""
        candidates = data.get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts)

        usage_data = data.get("usageMetadata", {})

        return ChatCompletionResponse(
            id=f"chatcmpl-{uuid.uuid4().hex[:12]}",
            created=0,
            model=request.model,
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=Message(role="assistant", content=text),
                    finish_reason="stop",
                )
            ],
            usage=Usage(
                prompt_tokens=usage_data.get("promptTokenCount", 0),
                completion_tokens=usage_data.get("candidatesTokenCount", 0),
                total_tokens=usage_data.get("totalTokenCount", 0),
            ),
        )

    async def chat_completion_stream(self, request: ChatCompletionRequest) -> AsyncIterator[str]:
        payload = self._build_payload(request)

        async with self.client.stream(
            "POST",
            f"{self.api_endpoint}/v1beta/models/{request.model}:streamGenerateContent?key={self.api_key}&alt=sse",
            headers=self._build_headers(),
            json=payload,
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    data = json.loads(line[6:])
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        text = "".join(p.get("text", "") for p in parts)
                        if text:
                            chunk = {
                                "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
                                "object": "chat.completion.chunk",
                                "created": 0,
                                "model": request.model,
                                "choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}],
                            }
                            yield f"data: {json.dumps(chunk)}\n\n"
            yield "data: [DONE]\n\n"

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
        raise NotImplementedError("Gemini adapter does not support embeddings in this project yet")

    async def image_generation(self, request: ImageGenerationRequest) -> ImageGenerationResponse:
        raise NotImplementedError("Gemini adapter does not support image generation in this project yet")
    # // AIGC END
