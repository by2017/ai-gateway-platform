"""审计日志模块"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import RequestLog


async def log_request(
    db: AsyncSession,
    request_id: str,
    api_key_id: str | None,
    model: str,
    provider: str,
    status_code: int,
    input_tokens: int = 0,
    output_tokens: int = 0,
    latency_ms: float = 0.0,
    cost: float = 0.0,
    error_message: str | None = None,
):
    """记录请求日志"""
    log = RequestLog(
        request_id=request_id,
        api_key_id=api_key_id,
        model=model,
        provider=provider,
        status_code=status_code,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_ms=latency_ms,
        cost=cost,
        error_message=error_message,
    )
    db.add(log)
    await db.commit()


async def get_audit_logs(
    db: AsyncSession,
    limit: int = 100,
    offset: int = 0,
    model: str | None = None,
    status_code: int | None = None,
) -> list[RequestLog]:
    """查询审计日志"""
    query = select(RequestLog).order_by(RequestLog.created_at.desc())
    if model:
        query = query.where(RequestLog.model == model)
    if status_code:
        query = query.where(RequestLog.status_code == status_code)
    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())
