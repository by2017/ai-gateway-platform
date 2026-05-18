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
    ChatCompletionRequest,
    EmbeddingRequest,
    ImageGenerationRequest,
    ModelInfo,
    ModelListResponse,
    CompletionRequest,
)
from app.utils import decrypt_secret, format_cost

from sqlalchemy import select

proxy_router = APIRouter()


# // AIGC START
@dataclass
class RuntimeTarget:
    api_key_record: APIKey
    model_name: str
    provider: str
    api_endpoint: str
    api_key: str
    api_type: str


def _estimate_text_tokens(value) -> int:
    if isinstance(value, str):
        return max(1, len(value) // 4)
    if isinstance(value, list):
        return sum(_estimate_text_tokens(item) for item in value) or 1
    return 1
# // AIGC END


async def _get_api_key(request: Request, db: AsyncSession = Depends(get_db)) -> APIKey | None:
    """从请求中提取 API Key（支持 Header 和 Query）"""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        key = auth_header[7:]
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
        api_key=api_key,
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
    adapter = get_adapter(runtime.api_type, runtime.api_endpoint, runtime.api_key)
    try:
        if req.stream:
            return await _handle_stream(
                adapter,
                req,
                request_id,
                runtime.api_key_record,
                runtime.model_name,
                runtime.provider,
                db,
                start_time,
            )
        else:
            return await _handle_sync(
                adapter,
                req,
                request_id,
                runtime.api_key_record,
                runtime.model_name,
                runtime.provider,
                db,
                start_time,
            )
    except HTTPException:
        rate_limit_manager.record_model_failure(runtime.model_name)
        raise
    except NotImplementedError as e:
        rate_limit_manager.record_model_failure(runtime.model_name)
        await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, start_time, str(e))
        raise HTTPException(status_code=501, detail=str(e))
    except Exception as e:
        rate_limit_manager.record_model_failure(runtime.model_name)
        await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, start_time, str(e))
        raise HTTPException(status_code=502, detail=f"Model API error: {str(e)}")
    finally:
        await adapter.close()


async def _handle_sync(adapter, req, request_id, api_key_record, model, provider, db, start_time):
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

    return response


async def _handle_stream(adapter, req, request_id, api_key_record, model, provider, db, start_time):
    """处理流式请求"""
    req.model = model

    async def event_generator():
        full_content = ""
        input_tokens = 0
        output_tokens = 0

        try:
            async for chunk in adapter.chat_completion_stream(req):
                yield chunk
                # 解析 chunk 获取内容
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
        except Exception as e:
            error_chunk = {
                "error": {"message": str(e), "type": "server_error"}
            }
            yield f"data: {json.dumps(error_chunk)}\n\n"

        latency_ms = (time.time() - start_time) * 1000
        # 粗略估算 token 数
        output_tokens = max(1, len(full_content) // 4) if full_content else 0
        input_tokens = sum(len(m.content) // 4 for m in req.messages if isinstance(m.content, str)) or 1

        rate_limit_manager.record_model_success(model)
        model_router.record_latency(model, latency_ms)
        await log_request(db, request_id, api_key_record.id, model, provider, 200, input_tokens, output_tokens, latency_ms)
        await update_key_usage(db, api_key_record, input_tokens + output_tokens)
        await record_usage(db, api_key_record.user_id, model, provider, input_tokens, output_tokens)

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
    adapter = get_adapter(runtime.api_type, runtime.api_endpoint, runtime.api_key)
    try:
        if req.stream:
            return await _handle_completion_stream(
                adapter,
                req,
                request_id,
                runtime.api_key_record,
                runtime.model_name,
                runtime.provider,
                db,
                start_time,
            )
        return await _handle_completion_sync(
            adapter,
            req,
            request_id,
            runtime.api_key_record,
            runtime.model_name,
            runtime.provider,
            db,
            start_time,
        )
    except HTTPException:
        rate_limit_manager.record_model_failure(runtime.model_name)
        raise
    except NotImplementedError as e:
        rate_limit_manager.record_model_failure(runtime.model_name)
        await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, start_time, str(e))
        raise HTTPException(status_code=501, detail=str(e))
    except Exception as e:
        rate_limit_manager.record_model_failure(runtime.model_name)
        await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, start_time, str(e))
        raise HTTPException(status_code=502, detail=f"Model API error: {str(e)}")
    finally:
        await adapter.close()


async def _handle_completion_sync(adapter, req, request_id, api_key_record, model, provider, db, start_time):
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
    return response


async def _handle_completion_stream(adapter, req, request_id, api_key_record, model, provider, db, start_time):
    req.model = model

    async def event_generator():
        full_text = ""
        try:
            async for chunk in adapter.completion_stream(req):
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
        except Exception as e:
            error_chunk = {"error": {"message": str(e), "type": "server_error"}}
            yield f"data: {json.dumps(error_chunk)}\n\n"

        latency_ms = (time.time() - start_time) * 1000
        input_tokens = _estimate_text_tokens(req.prompt)
        output_tokens = _estimate_text_tokens(full_text)
        await log_request(db, request_id, api_key_record.id, model, provider, 200, input_tokens, output_tokens, latency_ms)
        await update_key_usage(db, api_key_record, input_tokens + output_tokens)
        await record_usage(db, api_key_record.user_id, model, provider, input_tokens, output_tokens)
        rate_limit_manager.record_model_success(model)
        model_router.record_latency(model, latency_ms)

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
    adapter = get_adapter(runtime.api_type, runtime.api_endpoint, runtime.api_key)
    try:
        req.model = runtime.model_name
        response = await adapter.embeddings(req)
        latency_ms = (time.time() - start_time) * 1000
        input_tokens = response.usage.prompt_tokens or _estimate_text_tokens(req.input)
        output_tokens = 0
        await log_request(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, 200, input_tokens, output_tokens, latency_ms, 0.0)
        await update_key_usage(db, runtime.api_key_record, input_tokens)
        await record_usage(db, runtime.api_key_record.user_id, runtime.model_name, runtime.provider, input_tokens, output_tokens)
        rate_limit_manager.record_model_success(runtime.model_name)
        model_router.record_latency(runtime.model_name, latency_ms)
        return response
    except HTTPException:
        rate_limit_manager.record_model_failure(runtime.model_name)
        raise
    except NotImplementedError as e:
        rate_limit_manager.record_model_failure(runtime.model_name)
        await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, start_time, str(e))
        raise HTTPException(status_code=501, detail=str(e))
    except Exception as e:
        rate_limit_manager.record_model_failure(runtime.model_name)
        await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, start_time, str(e))
        raise HTTPException(status_code=502, detail=f"Model API error: {str(e)}")
    finally:
        await adapter.close()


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
    adapter = get_adapter(runtime.api_type, runtime.api_endpoint, runtime.api_key)
    try:
        req.model = runtime.model_name
        response = await adapter.image_generation(req)
        latency_ms = (time.time() - start_time) * 1000
        await log_request(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, 200, 0, 0, latency_ms, 0.0)
        rate_limit_manager.record_model_success(runtime.model_name)
        model_router.record_latency(runtime.model_name, latency_ms)
        return response
    except HTTPException:
        rate_limit_manager.record_model_failure(runtime.model_name)
        raise
    except NotImplementedError as e:
        rate_limit_manager.record_model_failure(runtime.model_name)
        await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, start_time, str(e))
        raise HTTPException(status_code=501, detail=str(e))
    except Exception as e:
        rate_limit_manager.record_model_failure(runtime.model_name)
        await _log_proxy_failure(db, request_id, runtime.api_key_record.id, runtime.model_name, runtime.provider, start_time, str(e))
        raise HTTPException(status_code=502, detail=f"Model API error: {str(e)}")
    finally:
        await adapter.close()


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
