"""智能路由模块"""
import random
import time
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Model, Route


@dataclass
class RouteTarget:
    model: str
    provider: str
    weight: int = 100
    api_type: str = "openai"
    api_endpoint: str = ""
    api_key: str = ""


@dataclass
class RouteResult:
    target: RouteTarget
    all_targets: list[RouteTarget] = field(default_factory=list)


class Router:
    """智能路由器"""

    def __init__(self):
        self._latency_cache: dict[str, list[float]] = {}  # model -> recent latencies

    def record_latency(self, model: str, latency_ms: float):
        if model not in self._latency_cache:
            self._latency_cache[model] = []
        self._latency_cache[model].append(latency_ms)
        # 只保留最近 100 条
        if len(self._latency_cache[model]) > 100:
            self._latency_cache[model] = self._latency_cache[model][-100:]

    def get_avg_latency(self, model: str) -> float:
        latencies = self._latency_cache.get(model, [])
        return sum(latencies) / len(latencies) if latencies else 9999.0

    async def resolve(
        self, db: AsyncSession, requested_model: str
    ) -> RouteResult | None:
        """根据请求的模型名，解析出路由目标"""
        # 查找匹配的路由规则
        result = await db.execute(
            select(Route)
            .where(Route.match_model == requested_model, Route.enabled == True)
            .order_by(Route.priority.desc())
        )
        route = result.scalar_one_or_none()

        if route:
            return self._resolve_by_route(route, requested_model)

        # 没有路由规则，直接匹配模型
        return await self._resolve_direct(db, requested_model)

    def _resolve_by_route(self, route: Route, requested_model: str) -> RouteResult:
        targets = []
        for t in route.targets:
            targets.append(RouteTarget(
                model=t.get("model", requested_model),
                provider=t.get("provider", ""),
                weight=t.get("weight", 100),
            ))

        fallbacks = []
        for t in route.fallback_targets:
            fallbacks.append(RouteTarget(
                model=t.get("model", requested_model),
                provider=t.get("provider", ""),
                weight=t.get("weight", 100),
            ))

        all_targets = targets + fallbacks

        if route.strategy == "round_robin":
            selected = self._round_robin(targets)
        elif route.strategy == "lowest_cost":
            selected = self._lowest_cost(targets)
        elif route.strategy == "lowest_latency":
            selected = self._lowest_latency(targets)
        else:  # fallback
            selected = targets[0] if targets else fallbacks[0] if fallbacks else None

        if selected is None:
            return None

        return RouteResult(target=selected, all_targets=all_targets)

    async def _resolve_direct(self, db: AsyncSession, model_name: str) -> RouteResult | None:
        result = await db.execute(
            select(Model).where(Model.name == model_name, Model.enabled == True)
        )
        model = result.scalar_one_or_none()
        if model is None:
            return None

        target = RouteTarget(
            model=model.name,
            provider=model.provider,
            api_type=model.api_type,
            api_endpoint=model.api_endpoint,
            api_key=model.api_key,
        )
        return RouteResult(target=target, all_targets=[target])

    def _round_robin(self, targets: list[RouteTarget]) -> RouteTarget | None:
        if not targets:
            return None
        return random.choice(targets)

    def _lowest_cost(self, targets: list[RouteTarget]) -> RouteTarget | None:
        if not targets:
            return None
        return targets[0]  # 简化：按权重排序，权重越高成本越低

    def _lowest_latency(self, targets: list[RouteTarget]) -> RouteTarget | None:
        if not targets:
            return None
        return min(targets, key=lambda t: self.get_avg_latency(t.model))


router = Router()
