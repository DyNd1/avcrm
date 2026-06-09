import redis
from config import Config

redis_client = redis.from_url(
    Config.REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=5
)

def store_otp(email: str, code: str) -> bool:
    """Сохраняем OTP с TTL"""
    try:
        key = f"otp:{email}"
        redis_client.setex(key, Config.OTP_TTL, code)
        return True
    except:
        return False

def verify_otp(email: str, code: str) -> bool:
    """Проверяем и удаляем OTP"""
    try:
        key = f"otp:{email}"
        stored = redis_client.get(key)
        if stored == code:
            redis_client.delete(key)
            return True
        return False
    except:
        return False

def cache_set(key: str, value: str, ttl: int = 3600) -> bool:
    """Универсальный кеш"""
    try:
        redis_client.setex(key, ttl, value)
        return True
    except:
        return False

def cache_get(key: str) -> str | None:
    try:
        return redis_client.get(key)
    except:
        return None