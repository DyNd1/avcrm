import os
import random
import smtplib
import logging
from email.mime.text import MIMEText
from datetime import datetime, timedelta
from decimal import Decimal
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify

from config import Config
# ✅ Исправленные импорты: log_activity берём из models.chat
from models.user import get_user_by_email, create_user, verify_password
from utils.redis_client import store_otp, verify_otp
from models.chat import log_activity, get_mongo_db
from models.client import get_clients
from models.deal import get_stages, get_deals_by_stage

logging.basicConfig(level=logging.INFO)

app = Flask(__name__)
app.config.from_object(Config)

try:
    from routes.auth import auth_bp
    from routes.chat_routes import chat_bp
    from routes.deals import deals_bp
    from routes.clients import clients_bp
    from routes.tasks import tasks_bp
    from routes.reports import reports_bp
    app.register_blueprint(reports_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(deals_bp)
    app.register_blueprint(clients_bp)
    app.register_blueprint(tasks_bp)
    logging.info("✅ Все Blueprint'ы зарегистрированы")
except ImportError as e:
    logging.error(f"❌ Ошибка импорта роутов: {e}")
    raise

def generate_otp() -> str:
    return str(random.randint(100000, 999999))

def send_email(to_email: str, code: str) -> bool:
    if not Config.EMAIL_USER or not Config.EMAIL_PASS:
        logging.info(f"⚠️ Email не настроен. Код для {to_email}: {code}")
        return True
    msg = MIMEText(f"Ваш код авторизации для AVcrm: {code}. Действует 10 минут.")
    msg["Subject"] = "Код авторизации AVcrm"
    msg["From"] = Config.EMAIL_USER
    msg["To"] = to_email
    try:
        with smtplib.SMTP(Config.SMTP_SERVER, Config.SMTP_PORT) as server:
            server.starttls()
            server.login(Config.EMAIL_USER, Config.EMAIL_PASS)
            server.send_message(msg)
        return True
    except Exception as e:
        logging.error(f"❌ Ошибка отправки: {e}")
        return False

@app.route("/")
def index(): 
    return redirect(url_for("auth.login"))

@app.route("/dashboard")
def dashboard():
    if "user_email" not in session: 
        return redirect(url_for("auth.login"))
    return render_template("dashboard.html", email=session["user_email"])

@app.route("/api/dashboard/stats")
def dashboard_stats():
    try:
        deals = get_deals_by_stage()
        total_value = sum(float(d.get("value", 0) or 0) for d in deals)
        deals_count = len(deals)

        stages = get_stages()
        stage_stats = []
        for s in stages:
            count = len([d for d in deals if d.get("stage_id") == s.get("id")])
            stage_stats.append({"name": str(s.get("name", "")), "count": count})

        closed_count = len([d for d in deals if d.get("stage_name") and "Закрыто" in str(d.get("stage_name", ""))])
        conversion = round((closed_count / deals_count * 100), 1) if deals_count > 0 else 0.0

        clients = get_clients()
        clients_count = len(clients)

        from collections import defaultdict
        trend_data = defaultdict(int)
        today = datetime.now().date()
        for d in deals:
            created = d.get("created_at")
            if created:
                if hasattr(created, 'date'): created = created.date()
                elif isinstance(created, str): 
                    try: created = datetime.fromisoformat(created.replace('Z','+00:00')).date()
                    except: pass
                days_ago = (today - created).days
                if 0 <= days_ago < 7:
                    label = (today - timedelta(days=days_ago)).strftime("%d.%m")
                    trend_data[label] += 1
        
        labels = [(today - timedelta(days=i)).strftime("%d.%m") for i in range(6, -1, -1)]
        trend_values = [trend_data.get(lbl, 0) for lbl in labels]

        recent = []
        db = get_mongo_db()
        if db is not None:
            try:
                acts = list(db["activity_log"].find().sort("timestamp", -1).limit(5))
                for a in acts:
                    a.pop('_id', None)
                    ts = a.get('timestamp')
                    recent.append({
                        "action": str(a.get("action", "")),
                        "user_email": str(a.get("user_email", "")),
                        "timestamp": ts.isoformat() if hasattr(ts, 'isoformat') else str(ts)
                    })
            except Exception as mongo_err:
                logging.warning(f"MongoDB activity error: {mongo_err}")

        return jsonify({
            "deals_count": deals_count,
            "total_value": total_value,
            "conversion": conversion,
            "clients_count": clients_count,
            "stages": stage_stats,
            "trend_labels": labels,
            "trend_values": trend_values,
            "recent_activity": recent
        })
    except Exception as e:
        logging.error(f"Dashboard stats error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)