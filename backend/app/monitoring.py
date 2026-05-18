"""监控统计模块"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from statistics import mean

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import RequestLog


# // AIGC START
def _percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    sorted_values = sorted(values)
    index = max(0, min(len(sorted_values) - 1, round((len(sorted_values) - 1) * percent)))
    return round(sorted_values[index], 2)


async def get_monitoring_stats(
    db: AsyncSession,
    window_minutes: int = 60,
    trend_points: int = 12,
) -> dict:
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=window_minutes)
    trend_start = now - timedelta(hours=24)

    window_logs_result = await db.execute(
        select(RequestLog)
        .where(RequestLog.created_at >= window_start)
        .order_by(RequestLog.created_at.asc())
    )
    trend_logs_result = await db.execute(
        select(RequestLog)
        .where(RequestLog.created_at >= trend_start)
        .order_by(RequestLog.created_at.asc())
    )

    window_logs = list(window_logs_result.scalars().all())
    trend_logs = list(trend_logs_result.scalars().all())

    success_requests = [log for log in window_logs if log.status_code < 400]
    error_requests = [log for log in window_logs if log.status_code >= 400]
    latency_values = [float(log.latency_ms or 0) for log in window_logs if log.latency_ms is not None]

    availability_map: dict[tuple[str, str], list[RequestLog]] = defaultdict(list)
    for log in trend_logs:
        availability_map[(log.model, log.provider)].append(log)

    availability = []
    for (model, provider), logs in sorted(
        availability_map.items(),
        key=lambda item: len(item[1]),
        reverse=True,
    ):
        success_count = sum(1 for log in logs if log.status_code < 400)
        avg_latency = mean(float(log.latency_ms or 0) for log in logs) if logs else 0.0
        availability.append(
            {
                "model": model,
                "provider": provider,
                "requests": len(logs),
                "success_rate": round((success_count / len(logs)) * 100, 2) if logs else 0.0,
                "avg_latency_ms": round(avg_latency, 2),
            }
        )

    # 近 24 小时按时间桶聚合请求与错误数，供前端绘制趋势图
    bucket_minutes = max(5, round((24 * 60) / max(trend_points, 1)))
    trend_map: dict[str, list[RequestLog]] = defaultdict(list)
    for log in trend_logs:
        created_at = log.created_at or now
        bucket_minute = (created_at.minute // bucket_minutes) * bucket_minutes
        bucket_time = created_at.replace(minute=bucket_minute, second=0, microsecond=0)
        trend_map[bucket_time.isoformat()] .append(log)

    trends = []
    for bucket_time in sorted(trend_map.keys()):
        logs = trend_map[bucket_time]
        trends.append(
            {
                "time": bucket_time,
                "requests": len(logs),
                "errors": sum(1 for log in logs if log.status_code >= 400),
                "avg_latency_ms": round(
                    mean(float(log.latency_ms or 0) for log in logs) if logs else 0.0,
                    2,
                ),
            }
        )

    total_requests = len(window_logs)
    error_count = len(error_requests)
    return {
        "summary": {
            "window_minutes": window_minutes,
            "total_requests": total_requests,
            "success_requests": len(success_requests),
            "error_requests": error_count,
            "error_rate": round((error_count / total_requests) * 100, 2) if total_requests else 0.0,
            "qps": round(total_requests / (window_minutes * 60), 4) if window_minutes else 0.0,
            "p50_latency_ms": _percentile(latency_values, 0.50),
            "p90_latency_ms": _percentile(latency_values, 0.90),
            "p99_latency_ms": _percentile(latency_values, 0.99),
            "avg_latency_ms": round(mean(latency_values), 2) if latency_values else 0.0,
        },
        "availability": availability[:10],
        "trends": trends[-trend_points:],
    }
# // AIGC END
