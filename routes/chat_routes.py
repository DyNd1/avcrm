from flask import Blueprint, request, jsonify, render_template, session, redirect, url_for
from models.chat import ChatMessage, get_mongo_db
from models.user import get_user_by_email, get_colleagues
from bson import ObjectId
from datetime import datetime
from functools import wraps
import logging

logger = logging.getLogger(__name__)
chat_bp = Blueprint('chat', __name__, url_prefix='/chat')

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_email" not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@chat_bp.route("/")
@login_required
def chat_list():
    try:
        colleagues = get_colleagues(session["user_email"])
        db = get_mongo_db()
        conversations = []
        # ✅ Явная проверка вместо if db:
        if db is not None:
            conversations = list(db["conversations"].find(
                {"participants": session["user_email"], "is_archived": False}
            ).sort("updated_at", -1).limit(20))

        result = []
        for conv in conversations:
            # ✅ FIX: db is not None вместо truthiness
            last_msg = db["messages"].find_one({"conversation_id": conv["_id"]}, sort=[("created_at", -1)]) if db is not None else None
            other_user = [p for p in conv["participants"] if p != session["user_email"]][0]
            col = next((c for c in colleagues if c["email"] == other_user), None)
            display_name = f"{col.get('first_name', '')} {col.get('last_name', '')}".strip() if col else other_user

            raw_date = last_msg["created_at"] if last_msg else conv.get("updated_at")
            time_str = raw_date.strftime("%H:%M") if hasattr(raw_date, "strftime") else (raw_date[11:16] if isinstance(raw_date, str) else "")

            result.append({
                "id": str(conv["_id"]),
                "with_user": other_user,
                "display_name": display_name,
                "last_message": (last_msg.get("content", "")[:50] + "...") if last_msg else "",
                "updated_at": time_str
            })

        return render_template("chat_list.html", conversations=result, colleagues=colleagues, current_user=session["user_email"])
    except Exception as e:
        logger.error(f"❌ chat_list: {e}", exc_info=True)
        return f"Ошибка: {str(e)}", 500

@chat_bp.route("/api/colleagues", methods=["GET"])
@login_required
def api_colleagues():
    colleagues = get_colleagues(session["user_email"])
    return jsonify([{
        "id": c["id"],
        "email": c["email"],
        "name": f"{c.get('first_name', '')} {c.get('last_name', '')}".strip(),
        "phone": c.get("phone", "")
    } for c in colleagues])

@chat_bp.route("/with/<target_email>")
@login_required
def open_chat(target_email):
    colleague = get_user_by_email(target_email)
    if not colleague or target_email == session["user_email"]:
        return "Пользователь не найден или нельзя чатиться с собой", 404

    db = get_mongo_db()
    if db is None: return "MongoDB недоступна", 503

    participants = sorted([session["user_email"], target_email])
    conv = db["conversations"].find_one({"participants": participants})

    if not conv:
        result = db["conversations"].insert_one({
            "participants": participants,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "is_archived": False
        })
        conv_id = str(result.inserted_id)
    else:
        conv_id = str(conv["_id"])

    ChatMessage.mark_as_read(conv_id, session["user_email"])
    return render_template("chat.html", 
                         conversation_id=conv_id,
                         with_user=target_email,
                         colleague_name=f"{colleague.get('first_name', '')} {colleague.get('last_name', '')}".strip(),
                         current_user=session["user_email"])

@chat_bp.route("/api/<conversation_id>/messages", methods=["GET"])
@login_required
def api_get_messages(conversation_id):
    db = get_mongo_db()
    if db is None: return jsonify([])

    try:
        conv_obj_id = ObjectId(conversation_id)
        msgs = list(db["messages"].find({"conversation_id": conv_obj_id}).sort("created_at", -1).limit(50))
        return jsonify([{
            "id": str(m["_id"]), "from": m["from_email"], "content": m["content"],
            "timestamp": m["created_at"].isoformat() if hasattr(m["created_at"], "isoformat") else str(m["created_at"]),
            "is_mine": m["from_email"] == session["user_email"]
        } for m in msgs])
    except Exception as e:
        logger.error(f"❌ GET messages: {e}")
        return jsonify([])

@chat_bp.route("/api/<conversation_id>/messages", methods=["POST"])
@login_required
def api_send_message(conversation_id):
    try:
        data = request.get_json()
        content = data.get("content", "").strip()
        if not content: return jsonify({"error": "Пустое сообщение"}), 400
        success = ChatMessage.send(conversation_id, session["user_email"], content)
        return jsonify({"status": "ok"}) if success else (jsonify({"error": "Ошибка БД"}), 500)
    except Exception as e:
        logger.error(f"❌ POST message: {e}")
        return jsonify({"error": str(e)}), 500

@chat_bp.route("/api/<conversation_id>/read", methods=["POST"])
@login_required
def api_mark_read(conversation_id):
    count = ChatMessage.mark_as_read(conversation_id, session["user_email"])
    return jsonify({"status": "ok", "marked": count})