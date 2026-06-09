import os
from datetime import timedelta
from dotenv import load_dotenv
from urllib.parse import quote_plus

load_dotenv()

class Config:
    # 🔐 Безопасность
    SECRET_KEY = os.getenv("SECRET_KEY", os.urandom(32))
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    
    # 🔹 PostgreSQL
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        f"postgresql://{os.getenv('DB_USER', 'avcrm_user')}:"
        f"{os.getenv('DB_PASSWORD', 'devpass123')}@"
        f"{os.getenv('DB_HOST', 'postgres')}:"
        f"{os.getenv('DB_PORT', '5432')}/"
        f"{os.getenv('DB_NAME', 'avcrm')}"
    )
    
    # 🔹 Redis
    REDIS_URL = os.getenv(
        "REDIS_URL",
        f"redis://:{os.getenv('REDIS_PASSWORD', 'redispass123')}@"
        f"{os.getenv('REDIS_HOST', 'redis')}:"
        f"{os.getenv('REDIS_PORT', '6379')}/0"
    )
    OTP_TTL = int(os.getenv("OTP_TTL", "600"))
    
    # 🔹 MongoDB (адаптивный URI)
    MONGO_USER = os.getenv("MONGO_USER", "")
    MONGO_PASSWORD = os.getenv("MONGO_PASSWORD", "")
    MONGO_HOST = os.getenv("MONGO_HOST", "mongo")
    MONGO_PORT = os.getenv("MONGO_PORT", "27017")
    MONGO_DB = os.getenv("MONGO_DB", "avcrm_chats")
    
    if MONGO_USER and MONGO_PASSWORD:
        MONGO_URI = (
            f"mongodb://{MONGO_USER}:"
            f"{quote_plus(MONGO_PASSWORD)}@"
            f"{MONGO_HOST}:{MONGO_PORT}/"
            f"{MONGO_DB}?authSource=admin&authMechanism=SCRAM-SHA-256"
        )
    else:
        MONGO_URI = f"mongodb://{MONGO_HOST}:{MONGO_PORT}/{MONGO_DB}"
    
    # 🔹 Email (Яндекс)
    EMAIL_USER = os.getenv("EMAIL_USER")
    EMAIL_PASS = os.getenv("EMAIL_PASS")
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.yandex.ru")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    
    RATELIMIT_ENABLED = os.getenv("RATELIMIT_ENABLED", "True") == "True"