"""管理后台 API"""
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import APIKey, Model, RequestLog, Route, SystemSetting, UpstreamAccount
from app.schemas import (
    AdminLoginRequest, AdminLoginResponse,
    APIKeyCreate, APIKeyCreateResponse, APIKeyResponse,
    AuditLogResponse,
    DailyUsageResponse,
    HealthResponse,
    MonitoringStatsResponse,
    ModelCreate, ModelResponse, ModelUpdate,
    ModelUsageResponse,
    RouteCreate, RouteResponse, RouteUpdate,
    SystemSettingsResponse,
    SystemSettingsUpdate,
    BatchActionResponse,
    UpstreamAccountCreate,
    UpstreamAccountResponse,
    UpstreamAccountUpdate,
    UsageResponse,
)
from app.utils import encrypt_secret, generate_api_key, hash_api_key, normalize_base_url, now_utc
from app.billing import get_daily_usage, get_usage_by_model, get_usage_summary
from app.audit import get_audit_logs
from app.config import settings
from app.monitoring import get_monitoring_stats

from datetime import datetime as dt

admin_router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])


# // AIGC START
async def _get_or_create_system_settings(db: AsyncSession) -> SystemSetting:
    result = await db.execute(select(SystemSetting).limit(1))
    system_settings = result.scalar_one_or_none()
    if system_settings is not None:
        return system_settings

    system_settings = SystemSetting(
        app_name=settings.APP_NAME,
        default_rate_limit=settings.DEFAULT_RATE_LIMIT,
        default_quota=settings.DEFAULT_QUOTA,
        allowed_origins=settings.CORS_ORIGINS,
    )
    db.add(system_settings)
    await db.commit()
    await db.refresh(system_settings)
    return system_settings
# // AIGC END


# ── 认证 ──────────────────────────────────────────────

@admin_router.post("/login", response_model=AdminLoginResponse)
async def admin_login(req: AdminLoginRequest):
    """管理员登录"""
    if req.email != settings.ADMIN_EMAIL or req.password != settings.ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    # 简化：返回固定 token
    return AdminLoginResponse(token="admin-token-aigateway", email=req.email)


# ── 模型管理 ──────────────────────────────────────────

@admin_router.get("/models", response_model=list[ModelResponse])
async def list_models(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Model).order_by(Model.created_at.desc()))
    return result.scalars().all()


@admin_router.post("/models", response_model=ModelResponse)
async def create_model(req: ModelCreate, db: AsyncSession = Depends(get_db)):
    # // AIGC START
    payload = req.model_dump()
    payload["api_key"] = encrypt_secret(payload.get("api_key", ""))
    model = Model(**payload)
    # // AIGC END
    db.add(model)
    await db.commit()
    await db.refresh(model)
    return model


@admin_router.get("/models/{model_id}", response_model=ModelResponse)
async def get_model(model_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Model).where(Model.id == model_id))
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    return model


@admin_router.put("/models/{model_id}", response_model=ModelResponse)
async def update_model(model_id: str, req: ModelUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Model).where(Model.id == model_id))
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    update_data = req.model_dump(exclude_unset=True)
    # // AIGC START
    if "api_key" in update_data and update_data["api_key"] is not None:
        update_data["api_key"] = encrypt_secret(update_data["api_key"])
    # // AIGC END
    for key, value in update_data.items():
        setattr(model, key, value)
    model.updated_at = now_utc()

    await db.commit()
    await db.refresh(model)
    return model


@admin_router.delete("/models/{model_id}")
async def delete_model(model_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Model).where(Model.id == model_id))
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    await db.delete(model)
    await db.commit()
    return {"detail": "Model deleted"}


# ── API Key 管理 ──────────────────────────────────────

@admin_router.get("/keys", response_model=list[APIKeyResponse])
async def list_keys(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(APIKey).order_by(APIKey.created_at.desc()))
    return result.scalars().all()


@admin_router.post("/keys", response_model=APIKeyCreateResponse)
async def create_key(req: APIKeyCreate, db: AsyncSession = Depends(get_db)):
    # // AIGC START
    system_settings = await _get_or_create_system_settings(db)
    # // AIGC END
    raw_key = generate_api_key()
    key_record = APIKey(
        key_hash=hash_api_key(raw_key),
        key_prefix=raw_key[:8] + "...",
        name=req.name,
        user_id=req.user_id,
        permissions=req.permissions,
        # // AIGC START
        rate_limit=req.rate_limit or system_settings.default_rate_limit,
        quota=req.quota or system_settings.default_quota,
        # // AIGC END
        expires_at=req.expires_at,
    )
    db.add(key_record)
    await db.commit()
    await db.refresh(key_record)

    # // AIGC START
    key_data = APIKeyResponse.model_validate(key_record).model_dump()
    return APIKeyCreateResponse(**key_data, key=raw_key)
    # // AIGC END


@admin_router.put("/keys/{key_id}", response_model=APIKeyResponse)
async def update_key(key_id: str, req: APIKeyCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(APIKey).where(APIKey.id == key_id))
    key_record = result.scalar_one_or_none()
    if not key_record:
        raise HTTPException(status_code=404, detail="API Key not found")

    key_record.name = req.name
    key_record.user_id = req.user_id
    key_record.permissions = req.permissions
    key_record.rate_limit = req.rate_limit
    key_record.quota = req.quota
    key_record.expires_at = req.expires_at

    await db.commit()
    await db.refresh(key_record)
    return key_record


@admin_router.delete("/keys/{key_id}")
async def delete_key(key_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(APIKey).where(APIKey.id == key_id))
    key_record = result.scalar_one_or_none()
    if not key_record:
        raise HTTPException(status_code=404, detail="API Key not found")
    key_record.enabled = False
    await db.commit()
    return {"detail": "API Key revoked"}


# // AIGC START
# ── 上游账号池管理 ─────────────────────────────────────

@admin_router.get("/upstream-accounts", response_model=list[UpstreamAccountResponse])
async def list_upstream_accounts(
    user_id: str | None = None,
    api_type: str | None = None,
    balance_status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(UpstreamAccount).order_by(UpstreamAccount.priority.desc(), UpstreamAccount.created_at.desc())
    if user_id:
        query = query.where(UpstreamAccount.user_id == user_id)
    if api_type:
        query = query.where(UpstreamAccount.api_type == api_type)
    if balance_status:
        query = query.where(UpstreamAccount.balance_status == balance_status)
    result = await db.execute(query)
    return list(result.scalars().all())


@admin_router.post("/upstream-accounts", response_model=UpstreamAccountResponse)
async def create_upstream_account(req: UpstreamAccountCreate, db: AsyncSession = Depends(get_db)):
    account = UpstreamAccount(
        name=req.name,
        user_id=req.user_id,
        provider=req.provider,
        api_type=req.api_type,
        base_url=normalize_base_url(req.api_type, req.base_url),
        api_key_encrypted=encrypt_secret(req.api_key),
        api_key_prefix=req.api_key[:8] + "..." if req.api_key else "empty",
        supported_models=req.supported_models,
        priority=req.priority,
        enabled=req.enabled,
        balance_status="unknown",
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return account


@admin_router.put("/upstream-accounts/{account_id}", response_model=UpstreamAccountResponse)
async def update_upstream_account(account_id: str, req: UpstreamAccountUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(UpstreamAccount).where(UpstreamAccount.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Upstream account not found")

    update_data = req.model_dump(exclude_unset=True)
    if "base_url" in update_data and update_data["base_url"] is not None:
        next_api_type = update_data.get("api_type", account.api_type)
        update_data["base_url"] = normalize_base_url(next_api_type, update_data["base_url"])
    if "api_key" in update_data and update_data["api_key"] is not None:
        raw_api_key = update_data.pop("api_key")
        account.api_key_encrypted = encrypt_secret(raw_api_key)
        account.api_key_prefix = raw_api_key[:8] + "..." if raw_api_key else "empty"

    for key, value in update_data.items():
        setattr(account, key, value)
    account.updated_at = now_utc()

    await db.commit()
    await db.refresh(account)
    return account


@admin_router.delete("/upstream-accounts/{account_id}")
async def delete_upstream_account(account_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(UpstreamAccount).where(UpstreamAccount.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Upstream account not found")
    await db.delete(account)
    await db.commit()
    return {"detail": "Upstream account deleted"}


@admin_router.post("/upstream-accounts/{account_id}/reset-balance", response_model=UpstreamAccountResponse)
async def reset_upstream_account_balance(account_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(UpstreamAccount).where(UpstreamAccount.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Upstream account not found")

    account.balance_status = "unknown"
    account.last_balance_error = None
    account.last_balance_error_at = None
    account.updated_at = now_utc()
    await db.commit()
    await db.refresh(account)
    return account


@admin_router.post("/upstream-accounts/reset-exhausted", response_model=BatchActionResponse)
async def reset_exhausted_upstream_accounts(
    user_id: str | None = None,
    api_type: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(UpstreamAccount).where(UpstreamAccount.balance_status == "exhausted")
    if user_id:
        query = query.where(UpstreamAccount.user_id == user_id)
    if api_type:
        query = query.where(UpstreamAccount.api_type == api_type)

    result = await db.execute(query)
    accounts = list(result.scalars().all())
    for account in accounts:
        account.balance_status = "unknown"
        account.last_balance_error = None
        account.last_balance_error_at = None
        account.updated_at = now_utc()

    await db.commit()
    return BatchActionResponse(
        updated_count=len(accounts),
        detail="Exhausted upstream accounts reset",
    )
# // AIGC END


# ── 路由管理 ──────────────────────────────────────────

@admin_router.get("/routes", response_model=list[RouteResponse])
async def list_routes(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Route).order_by(Route.priority.desc()))
    return result.scalars().all()


@admin_router.post("/routes", response_model=RouteResponse)
async def create_route(req: RouteCreate, db: AsyncSession = Depends(get_db)):
    route = Route(**req.model_dump())
    db.add(route)
    await db.commit()
    await db.refresh(route)
    return route


@admin_router.put("/routes/{route_id}", response_model=RouteResponse)
async def update_route(route_id: str, req: RouteUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Route).where(Route.id == route_id))
    route = result.scalar_one_or_none()
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")

    update_data = req.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(route, key, value)

    await db.commit()
    await db.refresh(route)
    return route


@admin_router.delete("/routes/{route_id}")
async def delete_route(route_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Route).where(Route.id == route_id))
    route = result.scalar_one_or_none()
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    await db.delete(route)
    await db.commit()
    return {"detail": "Route deleted"}


# ── 用量统计 ──────────────────────────────────────────

@admin_router.get("/usage", response_model=UsageResponse)
async def get_usage(db: AsyncSession = Depends(get_db)):
    return await get_usage_summary(db)


@admin_router.get("/usage/daily", response_model=list[DailyUsageResponse])
async def get_daily(db: AsyncSession = Depends(get_db)):
    return await get_daily_usage(db)


@admin_router.get("/usage/by-model", response_model=list[ModelUsageResponse])
async def get_by_model(db: AsyncSession = Depends(get_db)):
    return await get_usage_by_model(db)


# ── 审计日志 ──────────────────────────────────────────

@admin_router.get("/audit-logs", response_model=list[AuditLogResponse])
async def list_audit_logs(
    limit: int = 100,
    offset: int = 0,
    model: str | None = None,
    status_code: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await get_audit_logs(db, limit, offset, model, status_code)


# ── 健康检查 ──────────────────────────────────────────

_start_time = time.time()

@admin_router.get("/monitoring/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
    import time
    models_count = len((await db.execute(select(Model))).scalars().all())
    active_keys = len((await db.execute(select(APIKey).where(APIKey.enabled == True))).scalars().all())
    return HealthResponse(
        status="ok",
        version=settings.APP_VERSION,
        models_count=models_count,
        active_keys=active_keys,
        uptime=round(time.time() - _start_time, 2),
    )


# // AIGC START
@admin_router.get("/monitoring/stats", response_model=MonitoringStatsResponse)
async def monitoring_stats(
    window_minutes: int = 60,
    trend_points: int = 12,
    db: AsyncSession = Depends(get_db),
):
    window_minutes = max(5, min(window_minutes, 24 * 60))
    trend_points = max(6, min(trend_points, 48))
    return await get_monitoring_stats(db, window_minutes=window_minutes, trend_points=trend_points)


@admin_router.get("/settings", response_model=SystemSettingsResponse)
async def get_system_settings(db: AsyncSession = Depends(get_db)):
    return await _get_or_create_system_settings(db)


@admin_router.put("/settings", response_model=SystemSettingsResponse)
async def update_system_settings(req: SystemSettingsUpdate, db: AsyncSession = Depends(get_db)):
    system_settings = await _get_or_create_system_settings(db)
    update_data = req.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(system_settings, key, value)

    system_settings.updated_at = now_utc()
    await db.commit()
    await db.refresh(system_settings)
    return system_settings
# // AIGC END
