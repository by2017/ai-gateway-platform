"""限流熔断模块"""
import time
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class CircuitBreaker:
    """熔断器"""
    failure_count: int = 0
    failure_threshold: int = 5
    recovery_timeout: float = 60.0  # 秒
    last_failure_time: float = 0.0
    state: str = "closed"  # closed / open / half-open

    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "open"

    def record_success(self):
        self.failure_count = 0
        self.state = "closed"

    def allow_request(self) -> bool:
        if self.state == "closed":
            return True
        if self.state == "open":
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "half-open"
                return True
            return False
        # half-open: 允许一个请求
        return True


class RateLimiter:
    """滑动窗口限流器"""

    def __init__(self):
        self._windows: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        now = time.time()
        window_start = now - window_seconds

        # 清理过期记录
        self._windows[key] = [t for t in self._windows[key] if t > window_start]

        if len(self._windows[key]) >= limit:
            return False

        self._windows[key].append(now)
        return True


class RateLimitManager:
    """限流管理器"""

    def __init__(self):
        self.rate_limiter = RateLimiter()
        self.circuit_breakers: dict[str, CircuitBreaker] = {}

    def check_rate_limit(self, key: str, limit: int) -> bool:
        return self.rate_limiter.is_allowed(key, limit)

    def get_circuit_breaker(self, model: str) -> CircuitBreaker:
        if model not in self.circuit_breakers:
            self.circuit_breakers[model] = CircuitBreaker()
        return self.circuit_breakers[model]

    def record_model_failure(self, model: str):
        cb = self.get_circuit_breaker(model)
        cb.record_failure()

    def record_model_success(self, model: str):
        cb = self.get_circuit_breaker(model)
        cb.record_success()

    def can_call_model(self, model: str) -> bool:
        cb = self.get_circuit_breaker(model)
        return cb.allow_request()


rate_limit_manager = RateLimitManager()
