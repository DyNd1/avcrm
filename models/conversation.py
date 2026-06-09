# models/conversation.py
from pymongo import MongoClient, ASCENDING
from datetime import datetime
from config import Config
import logging

logger = logging.getLogger(__name__)

class Conversation:
    _client = None
    _db = None
    
    @classmethod
    def _get_collection(cls):
        """Ленивое подключение к MongoDB"""
        if cls._db is None:
            try:
                cls._client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=5000)
                cls._client.admin.command('ping')
                cls._db = cls._client.get_default_database()
                # Индексы для быстрых запросов
                cls._db["conversations"].create_index([("participants", ASCENDING), ("updated_at", -1)])
                cls._db["messages"].create_index([("conversation_id", ASCENDING), ("created_at", ASCENDING)])
                logger.info("✅ MongoDB collections initialized")
            except Exception as e:
                logger.warning(f"⚠️ MongoDB не доступна: {e}")
                return None
        return cls._db["conversations"]
    
    @staticmethod
    def _get_messages_collection():
        db = Conversation._get_collection()
        return db.database["messages"] if db else None
    
    @classmethod
    def get_or_create(cls, user1_email: str, user2_email: str) -> str:
        """Создаёт или возвращает существующий диалог между двумя пользователями"""
        conversations = cls._get_collection()
        if not conversations:
            return None
        
        # Уникальный ID диалога: сортируем email, чтобы "A->B" и "B->A" были одним диалогом
        participants = sorted([user1_email, user2_email])
        
        conv = conversations.find_one({"participants": participants})
        if conv:
            # Обновляем время последнего сообщения
            conversations.update_one(
                {"_id": conv["_id"]}, 
                {"$set": {"updated_at": datetime.utcnow()}}
            )
            return str(conv["_id"])
        
        # Создаём новый диалог
        result = conversations.insert_one({
            "participants": participants,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "is_archived": False
        })
        return str(result.inserted_id)
    
    @classmethod
    def get_user_conversations(cls, user_email: str, limit: int = 20) -> list:
        """Список диалогов пользователя с последним сообщением"""
        conversations = cls._get_collection()
        messages = cls._get_messages_collection()
        if not conversations or not messages:
            return []
        
        # Находим все диалоги, где есть пользователь
        convs = list(conversations.find(
            {"participants": user_email, "is_archived": False}
        ).sort("updated_at", -1).limit(limit))
        
        # Для каждого диалога подтягиваем последнее сообщение и собеседника
        result = []
        for conv in convs:
            last_msg = messages.find_one(
                {"conversation_id": str(conv["_id"])},
                sort=[("created_at", -1)]
            )
            # Определяем собеседника
            other_user = [p for p in conv["participants"] if p != user_email][0]
            
            result.append({
                "id": str(conv["_id"]),
                "with_user": other_user,
                "last_message": last_msg["content"] if last_msg else None,
                "last_message_time": last_msg["created_at"] if last_msg else conv["created_at"],
                "unread_count": 0  # Можно расширить позже
            })
        return result
    
    @classmethod
    def get_messages(cls, conversation_id: str, limit: int = 50, before: datetime = None) -> list:
        """История сообщений диалога (новые сверху)"""
        messages = cls._get_messages_collection()
        if not messages:
            return []
        
        query = {"conversation_id": conversation_id}
        if before:
            query["created_at"] = {"$lt": before}
        
        return list(messages.find(query)
                   .sort("created_at", -1)
                   .limit(limit))