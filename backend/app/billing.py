"""计费统计模块"""
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Model, UsageRecord, RequestLog
from app.utils import format_cost


async def record_usage(
    db: AsyncSession,
    user_id: str,
    model: str,
    provider: str,
    input_tokens: int,
    output_tokens: int,
):
    """记录一次调用的用量"""
    # 查询模型价格
    result = await db.execute(select(Model).where(Model.name == model))
    model_record = result.scalar_one_or_none()

    price_input = model_record.price_input if model_record else 0.0
    price_output = model_record.price_output if model_record else 0.0

    cost = format_cost(input_tokens, price_input) + format_cost(output_tokens, price_output)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    usage = UsageRecord(
        user_id=user_id,
        model=model,
        provider=provider,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost=cost,
        date=today,
    )
    db.add(usage)
    await db.commit()


async def get_usage_summary(db: AsyncSession, user_id: str | None = None) -> dict:
    """获取用量汇总"""
    query = select(
        func.sum(UsageRecord.input_tokens).label("total_input"),
        func.sum(UsageRecord.output_tokens).label("total_output"),
        func.sum(UsageRecord.cost).label("total_cost"),
        func.count(UsageRecord.id).label("total_requests"),
    )
    if user_id:
        query = query.where(UsageRecord.user_id == user_id)

    result = await db.execute(query)
    row = result.one()

    return {
        "total_input_tokens": row.total_input or 0,
        "total_output_tokens": row.total_output or 0,
        "total_cost": round(row.total_cost or 0, 6),
        "total_requests": row.total_requests or 0,
    }


async def get_daily_usage(db: AsyncSession, days: int = 30) -> list[dict]:
    """获取每日用量"""
    query = (
        select(
            UsageRecord.date,
            func.sum(UsageRecord.input_tokens).label("input_tokens"),
            func.sum(UsageRecord.output_tokens).label("output_tokens"),
            func.sum(UsageRecord.cost).label("cost"),
            func.count(UsageRecord.id).label("requests"),
        )
        .group_by(UsageRecord.date)
        .order_by(UsageRecord.date.desc())
        .limit(days)
    )
    result = await db.execute(query)
    return [
        {
            "date": row.date,
            "input_tokens": row.input_tokens or 0,
            "output_tokens": row.output_tokens or 0,
            "cost": round(row.cost or 0, 6),
            "requests": row.requests or 0,
        }
        for row in result.all()
    ]


async def get_usage_by_model(db: AsyncSession) -> list[dict]:
    """按模型统计用量"""
    query = (
        select(
            UsageRecord.model,
            UsageRecord.provider,
            func.sum(UsageRecord.input_tokens).label("input_tokens"),
            func.sum(UsageRecord.output_tokens).label("output_tokens"),
            func.sum(UsageRecord.cost).label("cost"),
            func.count(UsageRecord.id).label("requests"),
        )
        .group_by(UsageRecord.model, UsageRecord.provider)
        .order_by(func.sum(UsageRecord.cost).desc())
    )
    result = await db.execute(query)
    return [
        {
            "model": row.model,
            "provider": row.provider,
            "input_tokens": row.input_tokens or 0,
            "output_tokens": row.output_tokens or 0,
            "cost": round(row.cost or 0, 6),
            "requests": row.requests or 0,
        }
        for row in result.all()
    ]
