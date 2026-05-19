"""上游账号池与自动切换"""
import json
from dataclasses import dataclass

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import UpstreamAccount
from app.utils import decrypt_secret, now_utc


# // AIGC START
BALANCE_ERROR_PATTERNS = [
    "insufficient_quota",
    "quota exceeded",
    "exceeded your current quota",
    "insufficient balance",
    "insufficient credits",
    "credit balance",
    "credit balance is too low",
    "billing",
    "余额不足",
    "额度不足",
]


@dataclass
class UpstreamCandidate:
    account_id: str | None
    source: str
    name: str
    provider: str
    api_type: str
    base_url: str
    api_key: str
    priority: int = 0


async def get_upstream_candidates(
    db: AsyncSession,
    user_id: str,
    model_name: str,
    provider: str,
    api_type: str,
    default_base_url: str,
    default_api_key: str,
) -> list[UpstreamCandidate]:
    result = await db.execute(
        select(UpstreamAccount)
        .where(
            UpstreamAccount.user_id == user_id,
            UpstreamAccount.enabled == True,
            UpstreamAccount.api_type == api_type,
        )
        .order_by(UpstreamAccount.priority.desc(), UpstreamAccount.created_at.asc())
    )
    accounts = list(result.scalars().all())

    candidates: list[UpstreamCandidate] = []
    for account in accounts:
        if account.balance_status == "exhausted":
            continue
        supported_models = account.supported_models or []
        if supported_models and model_name not in supported_models:
            continue
        candidates.append(
            UpstreamCandidate(
                account_id=account.id,
                source="upstream_account",
                name=account.name,
                provider=account.provider or provider,
                api_type=account.api_type,
                base_url=account.base_url or default_base_url,
                api_key=decrypt_secret(account.api_key_encrypted),
                priority=account.priority,
            )
        )

    if default_base_url and default_api_key:
        candidates.append(
            UpstreamCandidate(
                account_id=None,
                source="model_default",
                name=f"{model_name}-default",
                provider=provider,
                api_type=api_type,
                base_url=default_base_url,
                api_key=default_api_key,
                priority=-999,
            )
        )

    return candidates


def detect_balance_exhausted_error(exc: Exception) -> tuple[bool, str]:
    status_code: int | None = None
    message = str(exc)

    if isinstance(exc, httpx.HTTPStatusError):
        status_code = exc.response.status_code
        try:
            payload = exc.response.json()
            message = json.dumps(payload, ensure_ascii=False)
        except Exception:
            message = exc.response.text or str(exc)

    normalized = message.lower()
    matched = any(pattern in normalized for pattern in BALANCE_ERROR_PATTERNS)
    if status_code == 402:
        matched = True
    if status_code == 429 and ("quota" in normalized or "credit" in normalized or "balance" in normalized):
        matched = True

    return matched, message


async def mark_upstream_account_success(db: AsyncSession, account_id: str | None):
    if not account_id:
        return
    result = await db.execute(select(UpstreamAccount).where(UpstreamAccount.id == account_id))
    account = result.scalar_one_or_none()
    if account is None:
        return
    account.balance_status = "available"
    account.last_balance_error = None
    account.last_balance_error_at = None
    account.last_used_at = now_utc()
    await db.commit()


async def mark_upstream_account_exhausted(db: AsyncSession, account_id: str | None, error_message: str):
    if not account_id:
        return
    result = await db.execute(select(UpstreamAccount).where(UpstreamAccount.id == account_id))
    account = result.scalar_one_or_none()
    if account is None:
        return
    account.balance_status = "exhausted"
    account.last_balance_error = error_message[:1000]
    account.last_balance_error_at = now_utc()
    account.last_used_at = now_utc()
    await db.commit()
# // AIGC END
