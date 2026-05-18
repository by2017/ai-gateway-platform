"""认证鉴权模块"""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import APIKey
from app.utils import hash_api_key


async def verify_api_key(db: AsyncSession, api_key: str) -> APIKey | None:
    """验证 API Key，返回对应的 APIKey 记录"""
    key_hash = hash_api_key(api_key)
    result = await db.execute(select(APIKey).where(APIKey.key_hash == key_hash))
    key_record = result.scalar_one_or_none()

    if key_record is None:
        return None
    if not key_record.enabled:
        return None
    if key_record.expires_at and key_record.expires_at < datetime.now(timezone.utc):
        return None

    return key_record


async def check_key_permissions(key_record: APIKey, model: str) -> bool:
    """检查 Key 是否有权限调用指定模型"""
    if not key_record.permissions:
        return True  # 空列表 = 全部允许
    return model in key_record.permissions


async def check_key_quota(key_record: APIKey) -> bool:
    """检查 Key 配额是否充足"""
    return key_record.quota_used < key_record.quota


async def update_key_usage(db: AsyncSession, key_record: APIKey, tokens: int):
    """更新 Key 用量"""
    key_record.quota_used += tokens
    key_record.last_used_at = datetime.now(timezone.utc)
    await db.commit()
