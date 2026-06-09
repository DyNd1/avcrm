from pymongo import MongoClient, ASCENDING
from bson import ObjectId
from datetime import datetime
from config import Config
import logging

logger = logging.getLogger(__name__)

_mongo_client = None
_db = None

def get_mongo_db():
    global _mongo_client, _db
    if _db is None:
        try:
            _mongo_client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=5000)
            _mongo_client.admin.command('ping')
            _db = _mongo_client.get_default_database()
            _db["activity_log"].create_index("timestamp")
            _db["messages"].create_index([("conversation_id", ASCENDING), ("created_at", ASCENDING)])
            _db["conversations"].create_index("participants")
            logger.info("✅ MongoDB подключена")
        except Exception as e:
            logger.warning(f"⚠️ MongoDB недоступна: {e}")
            return None
    return _db

def log_activity(user_email: str, action: str, details: dict = None):
    try:
        db = get_mongo_db()
        if db is None: return
        db["activity_log"].insert_one({
            "user_email": user_email,
            "action": action,
            "details": details or {},
            "timestamp": datetime.utcnow()
        })
    except Exception as e:
        logger.error(f"❌ Ошибка логирования: {e}")

class ChatMessage:
    @staticmethod
    def send(conversation_id: str, from_email: str, content: str, metadata: dict = None) -> bool:
        try:
            db = get_mongo_db()
            if db is None: return False

            conv_obj_id = ObjectId(conversation_id)
            db["messages"].insert_one({
                "conversation_id": conv_obj_id,
                "from_email": from_email,
                "content": content.strip(),
                "metadata": metadata or {},
                "created_at": datetime.utcnow(),
                "is_read": False
            })

            db["conversations"].update_one(
                {"_id": conv_obj_id},
                {"$set": {"updated_at": datetime.utcnow()}}
            )
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка отправки: {e}")
            return False

    @staticmethod
    def mark_as_read(conversation_id: str, user_email: str) -> int:
        try:
            db = get_mongo_db()
            if db is None: return 0
            conv_obj_id = ObjectId(conversation_id)
            result = db["messages"].update_many(
                {"conversation_id": conv_obj_id, "from_email": {"$ne": user_email}, "is_read": False},
                {"$set": {"is_read": True}}
            )
            return result.modified_count
        except Exception as e:
            logger.error(f"❌ Ошибка mark_as_read: {e}")
            return 0