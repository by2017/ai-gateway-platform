"""核心代理 API — OpenAI 兼容接口"""
import json
import time
import uuid
from dataclasses import dataclass

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.factory import get_adapter
from app.auth import check_key_permissions, check_key_quota, update_key_usage, verify_api_key
from app.billing import record_usage
from app.audit import log_request
from app.content_filter import (
    check_chat_request,
    check_completion_request,
    check_embedding_request,
    check_image_request,
)
from app.database import get_db
from app.models import APIKey, Model
from app.rate_limiter import rate_limit_manager
from app.router import router as model_router
from app.schemas import (
    AnthropicMessagesRequest,
    AnthropicMessagesResponse,
    AnthropicTextBlock,
    AnthropicUsageResponse,
    ChatCompletionRequest,
    EmbeddingRequest,
    ImageGenerationRequest,
    Message,
    ModelInfo,
    ModelListResponse,
    CompletionRequest,
)
from app.utils import decrypt_secret, format_cost
from app.upstream_accounts import (
    UpstreamCandidate,
    detect_balance_exhausted_error,
    get_upstream_candidates,
    mark_upstream_account_exhausted,
    mark_upstream_account_success,
)

from sqlalchemy import select

proxy_router = APIRouter()


# // AIGC START
@dataclass
class RuntimeTarget:
    api_key_record: APIKey
    model_name: str
    provider: str
    api_endpoint: str
    default_model_api_key: str
    api_type: str


def _estimate_text_tokens(value) -> int:
    if isinstance(value, str):
        return max(1, len(value) // 4)
    if isinstance(value, list):
        return sum(_estimate_text_tokens(item) for item in value) or 1
    return 1


def _extract_text_content(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(item.text if hasattr(item, "text") else str(item) for item in content)
    return str(content)


def _convert_anthropic_request(req: AnthropicMessagesRequest) -> ChatCompletionRequest:
    messages: list[Message] = []
    if req.system:
        messages.append(Message(role="system", content=_extract_text_content(req.system)))
    for message in req.messages:
        messages.append(Message(role=message.role, content=_extract_text_content(message.content)))
    return ChatCompletionRequest(
        model=req.model,
        messages=messages,
        max_tokens=req.max_tokens,
        temperature=req.temperature,
        top_p=req.top_p,
        stream=False,
    )


def _convert_to_anthropic_response(response) -> AnthropicMessagesResponse:
    text = ""
    stop_reason = "end_turn"
    if response.choices:
        choice = response.choices[0]
        text = choice.message.content if isinstance(choice.message.content, str) else str(choice.message.content)
        stop_reason = choice.finish_reason or "end_turn"
    return AnthropicMessagesResponse(
        id=response.id,
        content=[AnthropicTextBlock(text=text)],
        model=response.model,
        stop_reason=stop_reason,
        usage=AnthropicUsageResponse(
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens,
        ),
    )


def _format_anthropic_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
# // AIGC END


async def _get_api_key(request: Request, db: AsyncSession = Depends(get_db)) -> APIKey | None:
    """从请求中提取 API Key（支持 Header 和 Query）"""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        key = auth_header[7:]
    elif request.headers.get("x-api-key"):
        key = request.headers.get("x-api-key", "")
    else:
        key = request.query_params.get("api_key", "")

    if not key:
        return None

    return await verify_api_key(db, key)


# // AIGC START
async def _authorize_and_resolve_target(
    request: Request,
    db: AsyncSession,
    requested_model: str,
) -> RuntimeTarget:
    api_key_record = await _get_api_key(request, db)
    if api_key_record is None:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

    if not rate_limit_manager.check_rate_limit(api_key_record.id, api_key_record.rate_limit):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    if not await check_key_quota(api_key_record):
        raise HTTPException(status_code=402, detail="Quota exceeded")

    if not await check_key_permissions(api_key_record, requested_model):
        raise HTTPException(status_code=403, detail=f"Model '{requested_model}' not allowed for this key")

    route_result = await model_router.resolve(db, requested_model)
    if route_result is None:
        raise HTTPException(status_code=404, detail=f"Model '{requested_model}' not found or not enabled")

    target = route_result.target
    if not rate_limit_manager.can_call_model(target.model):
        for fb in route_result.all_targets[1:]:
            if rate_limit_manager.can_call_model(fb.model):
                target = fb
                break
        else:
            raise HTTPException(status_code=503, detail="All models are currently unavailable")

    model_result = await db.execute(select(Model).where(Model.name == target.model))
    model_record = model_result.scalar_one_or_none()
    api_endpoint = target.api_endpoint or (model_record.api_endpoint if model_record else "")
    api_key = target.api_key or (decrypt_secret(model_record.api_key) if model_record else "")
    api_type = target.api_type or (model_record.api_type if model_record else "openai")
    provider = target.provider or (model_record.provider if model_record else "unknown")

    if not api_endpoint:
        raise HTTPException(status_code=500, detail="Model endpoint not configured")

    return RuntimeTarget(
        api_key_record=api_key_record,
        model_name=target.model,
        provider=provider,
        api_endpoint=api_endpoint,
        default_model_api_key=api_key,
        api_type=api_type,
    )


async def _log_proxy_failure(
    db: AsyncSession,
    request_id: str,
    api_key_id: str | None,
    model: str,
    provider: str,
    start_time: float,
    error_message: str,
):
    latency_ms = (time.time() - start_time) * 1000
    await log_request(
        db,
        request_id,
        api_key_id,
        model,
        provider,
        status_code=500,
        latency_ms=latency_ms,
        error_message=error_message,
    )
# // AIGC END


# // AIGC START
async def _load_upstream_candidates(db: AsyncSession, runtime: RuntimeTarget) -> list[UpstreamCandidate]:
    candidates = await get_upstream_candidates(
        db=db,
        user_id=runtime.api_key_record.user_id,
        model_name=runtime.model_name,
        provider=runtime.provider,
        api_type=runtime.api_type,
        default_base_url=runtime.api_endpoint,
        default_api_key=runtime.default_model_api_key,
    )
    if not candidates:
        raise HTTPException(status_code=503, detail="No available upstream account or model credential configured")
    return candidates


async def _run_with_candidate_fallback(
    db: AsyncSession,
    request_id: str,
    runtime: RuntimeTarget,
    start_time: float,
    executor,
):
    candidates = await _load_upstream_candidates(db, runtime)
    last_balance_error: str | None = None

    for candidate in candidates:
        adapter = get_adapter(candidate.api_type, candidate.base_url, candidate.api_key)
        try:
            result = await executor(adapter, candidate)
            return result
        except NotImplementedError as e:
            await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, candidate.provider, start_time, str(e))
            raise HTTPException(status_code=501, detail=str(e))
        except Exception as e:
            is_balance_error, error_message = detect_balance_exhausted_error(e)
            if is_balance_error:
                last_balance_error = error_message
                await mark_upstream_account_exhausted(db, candidate.account_id, error_message)
                continue
            rate_limit_manager.record_model_failure(runtime.model_name)
            await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, candidate.provider, start_time, error_message)
            raise HTTPException(status_code=502, detail=f"Model API error: {error_message}")
        finally:
            await adapter.close()

    await _log_proxy_failure(
        db,
        request_id,
        runtime.api_key_record.id,
        runtime.model_name,
        runtime.provider,
        start_time,
        last_balance_error or "All upstream accounts are out of balance",
    )
    raise HTTPException(status_code=402, detail="All configured upstream accounts are out of balance")
# // AIGC END


@proxy_router.post("/v1/chat/completions")
async def chat_completions(
    req: ChatCompletionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """对话补全 — 核心接口"""
    request_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
    start_time = time.time()
    runtime = await _authorize_and_resolve_target(request, db, req.model)
    # // AIGC START
    sensitive_word = check_chat_request(req)
    if sensitive_word:
        await log_request(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, 400, error_message=f"Blocked by sensitive word filter: {sensitive_word}")
        raise HTTPException(status_code=400, detail=f"Request blocked by content filter: {sensitive_word}")
    # // AIGC END
    if req.stream:
        return await _handle_stream(
            db,
            req,
            request_id,
            runtime,
            start_time,
        )
    return await _run_with_candidate_fallback(
        db=db,
        request_id=request_id,
        runtime=runtime,
        start_time=start_time,
        executor=lambda adapter, candidate: _handle_sync(
            adapter,
            req,
            request_id,
            runtime.api_key_record,
            runtime.model_name,
            candidate.provider,
            candidate.account_id,
            db,
            start_time,
        ),
    )


async def _handle_sync(adapter, req, request_id, api_key_record, model, provider, upstream_account_id, db, start_time):
    """处理同步请求"""
    # 替换模型名为路由目标模型
    req.model = model
    response = await adapter.chat_completion(req)

    latency_ms = (time.time() - start_time) * 1000
    input_tokens = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens
    cost = format_cost(input_tokens, 0) + format_cost(output_tokens, 0)

    # 记录日志和用量
    rate_limit_manager.record_model_success(model)
    model_router.record_latency(model, latency_ms)
    await log_request(db, request_id, api_key_record.id, model, provider, 200, input_tokens, output_tokens, latency_ms, cost)
    await update_key_usage(db, api_key_record, input_tokens + output_tokens)
    await record_usage(db, api_key_record.user_id, model, provider, input_tokens, output_tokens)
    await mark_upstream_account_success(db, upstream_account_id)

    return response


async def _handle_stream(db, req, request_id, runtime: RuntimeTarget, start_time):
    """处理流式请求"""
    req.model = runtime.model_name
    candidates = await _load_upstream_candidates(db, runtime)

    async def event_generator():
        last_balance_error: str | None = None

        for candidate in candidates:
            adapter = get_adapter(candidate.api_type, candidate.base_url, candidate.api_key)
            full_content = ""
            started = False
            try:
                async for chunk in adapter.chat_completion_stream(req):
                    started = True
                    yield chunk
                    for line in chunk.strip().split("\n"):
                        if line.startswith("data: ") and line.strip() != "data: [DONE]":
                            try:
                                data = json.loads(line[6:])
                                choices = data.get("choices", [])
                                if choices:
                                    delta = choices[0].get("delta", {})
                                    content = delta.get("content", "")
                                    full_content += content
                            except json.JSONDecodeError:
                                pass

                latency_ms = (time.time() - start_time) * 1000
                output_tokens = max(1, len(full_content) // 4) if full_content else 0
                input_tokens = sum(len(m.content) // 4 for m in req.messages if isinstance(m.content, str)) or 1

                rate_limit_manager.record_model_success(runtime.model_name)
                model_router.record_latency(runtime.model_name, latency_ms)
                await log_request(db, request_id, runtime.api_key_record.id, runtime.model_name, candidate.provider, 200, input_tokens, output_tokens, latency_ms)
                await update_key_usage(db, runtime.api_key_record, input_tokens + output_tokens)
                await record_usage(db, runtime.api_key_record.user_id, runtime.model_name, candidate.provider, input_tokens, output_tokens)
                await mark_upstream_account_success(db, candidate.account_id)
                return
            except Exception as e:
                is_balance_error, error_message = detect_balance_exhausted_error(e)
                if is_balance_error and not started:
                    last_balance_error = error_message
                    await mark_upstream_account_exhausted(db, candidate.account_id, error_message)
                    continue
                error_chunk = {"error": {"message": error_message, "type": "server_error"}}
                await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, candidate.provider, start_time, error_message)
                yield f"data: {json.dumps(error_chunk)}\n\n"
                return
            finally:
                await adapter.close()

        error_chunk = {
            "error": {"message": last_balance_error or "All configured upstream accounts are out of balance", "type": "insufficient_quota"}
        }
        await _log_proxy_failure(
            db,
            request_id,
            runtime.api_key_record.id,
            runtime.model_name,
            runtime.provider,
            start_time,
            last_balance_error or "All configured upstream accounts are out of balance",
        )
        yield f"data: {json.dumps(error_chunk)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@proxy_router.post("/v1/completions")
async def completions(
    req: CompletionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """文本补全接口"""
    request_id = f"cmpl-{uuid.uuid4().hex[:12]}"
    start_time = time.time()
    runtime = await _authorize_and_resolve_target(request, db, req.model)
    # // AIGC START
    sensitive_word = check_completion_request(req)
    if sensitive_word:
        await log_request(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, 400, error_message=f"Blocked by sensitive word filter: {sensitive_word}")
        raise HTTPException(status_code=400, detail=f"Request blocked by content filter: {sensitive_word}")
    # // AIGC END
    if req.stream:
        return await _handle_completion_stream(
            db,
            req,
            request_id,
            runtime,
            start_time,
        )
    return await _run_with_candidate_fallback(
        db=db,
        request_id=request_id,
        runtime=runtime,
        start_time=start_time,
        executor=lambda adapter, candidate: _handle_completion_sync(
            adapter,
            req,
            request_id,
            runtime.api_key_record,
            runtime.model_name,
            candidate.provider,
            candidate.account_id,
            db,
            start_time,
        ),
    )


async def _handle_completion_sync(adapter, req, request_id, api_key_record, model, provider, upstream_account_id, db, start_time):
    req.model = model
    response = await adapter.completion(req)

    latency_ms = (time.time() - start_time) * 1000
    input_tokens = response.usage.prompt_tokens or _estimate_text_tokens(req.prompt)
    output_tokens = response.usage.completion_tokens or _estimate_text_tokens([choice.text for choice in response.choices])
    cost = format_cost(input_tokens, 0) + format_cost(output_tokens, 0)

    rate_limit_manager.record_model_success(model)
    model_router.record_latency(model, latency_ms)
    await log_request(db, request_id, api_key_record.id, model, provider, 200, input_tokens, output_tokens, latency_ms, cost)
    await update_key_usage(db, api_key_record, input_tokens + output_tokens)
    await record_usage(db, api_key_record.user_id, model, provider, input_tokens, output_tokens)
    await mark_upstream_account_success(db, upstream_account_id)
    return response


async def _handle_completion_stream(db, req, request_id, runtime: RuntimeTarget, start_time):
    req.model = runtime.model_name
    candidates = await _load_upstream_candidates(db, runtime)

    async def event_generator():
        last_balance_error: str | None = None

        for candidate in candidates:
            adapter = get_adapter(candidate.api_type, candidate.base_url, candidate.api_key)
            full_text = ""
            started = False
            try:
                async for chunk in adapter.completion_stream(req):
                    started = True
                    yield chunk
                    for line in chunk.strip().split("\n"):
                        if line.startswith("data: ") and line.strip() != "data: [DONE]":
                            try:
                                data = json.loads(line[6:])
                                for choice in data.get("choices", []):
                                    full_text += choice.get("text", "")
                                    full_text += choice.get("delta", {}).get("content", "")
                            except json.JSONDecodeError:
                                pass

                latency_ms = (time.time() - start_time) * 1000
                input_tokens = _estimate_text_tokens(req.prompt)
                output_tokens = _estimate_text_tokens(full_text)
                await log_request(db, request_id, runtime.api_key_record.id, runtime.model_name, candidate.provider, 200, input_tokens, output_tokens, latency_ms)
                await update_key_usage(db, runtime.api_key_record, input_tokens + output_tokens)
                await record_usage(db, runtime.api_key_record.user_id, runtime.model_name, candidate.provider, input_tokens, output_tokens)
                rate_limit_manager.record_model_success(runtime.model_name)
                model_router.record_latency(runtime.model_name, latency_ms)
                await mark_upstream_account_success(db, candidate.account_id)
                return
            except Exception as e:
                is_balance_error, error_message = detect_balance_exhausted_error(e)
                if is_balance_error and not started:
                    last_balance_error = error_message
                    await mark_upstream_account_exhausted(db, candidate.account_id, error_message)
                    continue
                await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, candidate.provider, start_time, error_message)
                error_chunk = {"error": {"message": error_message, "type": "server_error"}}
                yield f"data: {json.dumps(error_chunk)}\n\n"
                return
            finally:
                await adapter.close()

        await _log_proxy_failure(
            db,
            request_id,
            runtime.api_key_record.id,
            runtime.model_name,
            runtime.provider,
            start_time,
            last_balance_error or "All configured upstream accounts are out of balance",
        )
        error_chunk = {"error": {"message": last_balance_error or "All configured upstream accounts are out of balance", "type": "insufficient_quota"}}
        yield f"data: {json.dumps(error_chunk)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@proxy_router.post("/v1/embeddings")
async def embeddings(
    req: EmbeddingRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """向量嵌入接口"""
    request_id = f"embd-{uuid.uuid4().hex[:12]}"
    start_time = time.time()
    runtime = await _authorize_and_resolve_target(request, db, req.model)
    # // AIGC START
    sensitive_word = check_embedding_request(req)
    if sensitive_word:
        await log_request(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, 400, error_message=f"Blocked by sensitive word filter: {sensitive_word}")
        raise HTTPException(status_code=400, detail=f"Request blocked by content filter: {sensitive_word}")
    # // AIGC END
    return await _run_with_candidate_fallback(
        db=db,
        request_id=request_id,
        runtime=runtime,
        start_time=start_time,
        executor=lambda adapter, candidate: _handle_embedding_sync(
            adapter,
            req,
            request_id,
            runtime.api_key_record,
            runtime.model_name,
            candidate.provider,
            candidate.account_id,
            db,
            start_time,
        ),
    )


async def _handle_embedding_sync(adapter, req, request_id, api_key_record, model, provider, upstream_account_id, db, start_time):
    req.model = model
    response = await adapter.embeddings(req)
    latency_ms = (time.time() - start_time) * 1000
    input_tokens = response.usage.prompt_tokens or _estimate_text_tokens(req.input)
    output_tokens = 0
    await log_request(db, request_id, api_key_record.id, model, provider, 200, input_tokens, output_tokens, latency_ms, 0.0)
    await update_key_usage(db, api_key_record, input_tokens)
    await record_usage(db, api_key_record.user_id, model, provider, input_tokens, output_tokens)
    rate_limit_manager.record_model_success(model)
    model_router.record_latency(model, latency_ms)
    await mark_upstream_account_success(db, upstream_account_id)
    return response


@proxy_router.post("/v1/images/generations")
async def image_generations(
    req: ImageGenerationRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """图片生成接口"""
    request_id = f"imggen-{uuid.uuid4().hex[:12]}"
    start_time = time.time()
    runtime = await _authorize_and_resolve_target(request, db, req.model or "gpt-image-1")
    # // AIGC START
    sensitive_word = check_image_request(req)
    if sensitive_word:
        await log_request(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, 400, error_message=f"Blocked by sensitive word filter: {sensitive_word}")
        raise HTTPException(status_code=400, detail=f"Request blocked by content filter: {sensitive_word}")
    # // AIGC END
    return await _run_with_candidate_fallback(
        db=db,
        request_id=request_id,
        runtime=runtime,
        start_time=start_time,
        executor=lambda adapter, candidate: _handle_image_sync(
            adapter,
            req,
            request_id,
            runtime.api_key_record,
            runtime.model_name,
            candidate.provider,
            candidate.account_id,
            db,
            start_time,
        ),
    )


async def _handle_image_sync(adapter, req, request_id, api_key_record, model, provider, upstream_account_id, db, start_time):
    req.model = model
    response = await adapter.image_generation(req)
    latency_ms = (time.time() - start_time) * 1000
    await log_request(db, request_id, api_key_record.id, model, provider, 200, 0, 0, latency_ms, 0.0)
    rate_limit_manager.record_model_success(model)
    model_router.record_latency(model, latency_ms)
    await mark_upstream_account_success(db, upstream_account_id)
    return response


@proxy_router.get("/v1/models")
async def list_models(request: Request, db: AsyncSession = Depends(get_db)):
    """获取可用模型列表"""
    result = await db.execute(select(Model).where(Model.enabled == True))
    models = result.scalars().all()

    data = [
        ModelInfo(
            id=m.name,
            owned_by=m.provider,
        )
        for m in models
    ]
    return ModelListResponse(data=data)


@proxy_router.post("/anthropic/v1/messages", response_model=AnthropicMessagesResponse)
async def anthropic_messages(
    req: AnthropicMessagesRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Anthropic 兼容 Messages 接口"""
    if req.stream:
        return await _handle_anthropic_stream(req, request, db)

    chat_req = _convert_anthropic_request(req)
    request_id = f"anthropic-{uuid.uuid4().hex[:12]}"
    start_time = time.time()
    runtime = await _authorize_and_resolve_target(request, db, req.model)

    sensitive_word = check_chat_request(chat_req)
    if sensitive_word:
        await log_request(
            db,
            request_id,
            runtime.api_key_record.id,
            runtime.model_name,
            runtime.provider,
            400,
            error_message=f"Blocked by sensitive word filter: {sensitive_word}",
        )
        raise HTTPException(status_code=400, detail=f"Request blocked by content filter: {sensitive_word}")

    response = await _run_with_candidate_fallback(
        db=db,
        request_id=request_id,
        runtime=runtime,
        start_time=start_time,
        executor=lambda adapter, candidate: _handle_sync(
            adapter,
            chat_req,
            request_id,
            runtime.api_key_record,
            runtime.model_name,
            candidate.provider,
            candidate.account_id,
            db,
            start_time,
        ),
    )
    return _convert_to_anthropic_response(response)


async def _handle_anthropic_stream(
    req: AnthropicMessagesRequest,
    request: Request,
    db: AsyncSession,
):
    chat_req = _convert_anthropic_request(req)
    chat_req.stream = True
    request_id = f"anthropic-{uuid.uuid4().hex[:12]}"
    start_time = time.time()
    runtime = await _authorize_and_resolve_target(request, db, req.model)

    sensitive_word = check_chat_request(chat_req)
    if sensitive_word:
        await log_request(
            db,
            request_id,
            runtime.api_key_record.id,
            runtime.model_name,
            runtime.provider,
            400,
            error_message=f"Blocked by sensitive word filter: {sensitive_word}",
        )
        raise HTTPException(status_code=400, detail=f"Request blocked by content filter: {sensitive_word}")

    candidates = await _load_upstream_candidates(db, runtime)

    async def event_generator():
        last_balance_error: str | None = None

        for candidate in candidates:
            adapter = get_adapter(candidate.api_type, candidate.base_url, candidate.api_key)
            full_content = ""
            started = False
            response_id = f"msg_{uuid.uuid4().hex[:20]}"
            try:
                yield _format_anthropic_sse(
                    "message_start",
                    {
                        "type": "message_start",
                        "message": {
                            "id": response_id,
                            "type": "message",
                            "role": "assistant",
                            "content": [],
                            "model": runtime.model_name,
                            "stop_reason": None,
                            "stop_sequence": None,
                            "usage": {"input_tokens": 0, "output_tokens": 0},
                        },
                    },
                )
                yield _format_anthropic_sse(
                    "content_block_start",
                    {
                        "type": "content_block_start",
                        "index": 0,
                        "content_block": {"type": "text", "text": ""},
                    },
                )

                async for chunk in adapter.chat_completion_stream(chat_req):
                    for line in chunk.strip().split("\n"):
                        if not line.startswith("data: "):
                            continue
                        payload = line[6:]
                        if payload == "[DONE]":
                            continue
                        try:
                            data = json.loads(payload)
                        except json.JSONDecodeError:
                            continue

                        choices = data.get("choices", [])
                        if not choices:
                            continue
                        started = True
                        delta = choices[0].get("delta", {})
                        text = delta.get("content", "")
                        if text:
                            full_content += text
                            yield _format_anthropic_sse(
                                "content_block_delta",
                                {
                                    "type": "content_block_delta",
                                    "index": 0,
                                    "delta": {"type": "text_delta", "text": text},
                                },
                            )

                latency_ms = (time.time() - start_time) * 1000
                input_tokens = sum(len(m.content) // 4 for m in chat_req.messages if isinstance(m.content, str)) or 1
                output_tokens = max(1, len(full_content) // 4) if full_content else 0

                yield _format_anthropic_sse(
                    "content_block_stop",
                    {"type": "content_block_stop", "index": 0},
                )
                yield _format_anthropic_sse(
                    "message_delta",
                    {
                        "type": "message_delta",
                        "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                        "usage": {"output_tokens": output_tokens},
                    },
                )
                yield _format_anthropic_sse("message_stop", {"type": "message_stop"})

                rate_limit_manager.record_model_success(runtime.model_name)
                model_router.record_latency(runtime.model_name, latency_ms)
                await log_request(
                    db,
                    request_id,
                    runtime.api_key_record.id,
                    runtime.model_name,
                    candidate.provider,
                    200,
                    input_tokens,
                    output_tokens,
                    latency_ms,
                )
                await update_key_usage(db, runtime.api_key_record, input_tokens + output_tokens)
                await record_usage(db, runtime.api_key_record.user_id, runtime.model_name, candidate.provider, input_tokens, output_tokens)
                await mark_upstream_account_success(db, candidate.account_id)
                return
            except Exception as e:
                is_balance_error, error_message = detect_balance_exhausted_error(e)
                if is_balance_error and not started:
                    last_balance_error = error_message
                    await mark_upstream_account_exhausted(db, candidate.account_id, error_message)
                    continue

                await _log_proxy_failure(
                    db,
                    request_id,
                    runtime.api_key_record.id,
                    runtime.model_name,
                    candidate.provider,
                    start_time,
                    error_message,
                )
                yield _format_anthropic_sse(
                    "error",
                    {
                        "type": "error",
                        "error": {"type": "api_error", "message": error_message},
                    },
                )
                return
            finally:
                await adapter.close()

        await _log_proxy_failure(
            db,
            request_id,
            runtime.api_key_record.id,
            runtime.model_name,
            runtime.provider,
            start_time,
            last_balance_error or "All configured upstream accounts are out of balance",
        )
        yield _format_anthropic_sse(
            "error",
            {
                "type": "error",
                "error": {
                    "type": "invalid_request_error",
                    "message": last_balance_error or "All configured upstream accounts are out of balance",
                },
            },
        )

    return StreamingResponse(event_generator(), media_type="text/event-stream")
