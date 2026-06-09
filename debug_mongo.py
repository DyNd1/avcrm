# debug_mongo.py
import os
from urllib.parse import quote_plus
from pymongo import MongoClient

# Собираем URI вручную для отладки
uri = (
    f"mongodb://{os.getenv('MONGO_USER')}:"
    f"{quote_plus(os.getenv('MONGO_PASSWORD'))}@"
    f"{os.getenv('MONGO_HOST', 'localhost')}:"
    f"{os.getenv('MONGO_PORT', '27017')}/"
    f"{os.getenv('MONGO_DB', 'avcrm_chats')}?"
    f"authSource=admin"
)

print(f"🔗 URI: {uri.replace(os.getenv('MONGO_PASSWORD'), '***')}")

try:
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    client.admin.command('ping')
    print("✅ Подключение успешно!")
    print("📋 Базы:", client.list_database_names())
except Exception as e:
    print(f"❌ Ошибка: {type(e).__name__}: {e}")