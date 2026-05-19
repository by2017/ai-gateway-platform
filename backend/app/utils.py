"""工具函数"""
import base64
import hashlib
import secrets
import time
from datetime import datetime, timezone

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import settings


def generate_api_key() -> str:
    """生成 API Key: sk-xxxxxxxxxxxx"""
    return f"sk-{secrets.token_hex(24)}"


def hash_api_key(key: str) -> str:
    """SHA256 哈希 API Key"""
    return hashlib.sha256(key.encode()).hexdigest()


def now_timestamp() -> int:
    return int(time.time())


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def format_cost(tokens: int, price_per_million: float) -> float:
    """计算费用（美元）"""
    return round(tokens * price_per_million / 1_000_000, 6)


# // AIGC START
def _get_encryption_key() -> bytes:
    return hashlib.sha256(settings.ENCRYPTION_KEY.encode()).digest()


def encrypt_secret(value: str) -> str:
    if not value:
        return value
    aesgcm = AESGCM(_get_encryption_key())
    nonce = secrets.token_bytes(12)
    encrypted = aesgcm.encrypt(nonce, value.encode(), None)
    return "enc:" + base64.urlsafe_b64encode(nonce + encrypted).decode()


def decrypt_secret(value: str) -> str:
    if not value:
        return value
    if not value.startswith("enc:"):
        return value
    payload = base64.urlsafe_b64decode(value[4:].encode())
    nonce, ciphertext = payload[:12], payload[12:]
    aesgcm = AESGCM(_get_encryption_key())
    return aesgcm.decrypt(nonce, ciphertext, None).decode()


def find_sensitive_word(texts: list[str]) -> str | None:
    normalized_text = "\n".join(texts).lower()
    for word in settings.SENSITIVE_WORDS:
        if word and word.lower() in normalized_text:
            return word
    return None


def normalize_base_url(api_type: str, base_url: str) -> str:
    normalized = (base_url or "").rstrip("/")
    if api_type in {"openai", "anthropic"}:
        if normalized.endswith("/v1/messages"):
            normalized = normalized[: -len("/v1/messages")]
        elif normalized.endswith("/v1"):
            normalized = normalized[: -len("/v1")]
    return normalized
# // AIGC END
