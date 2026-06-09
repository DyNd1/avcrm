# models/user.py
import psycopg2
from psycopg2.extras import RealDictCursor
from config import Config
import hashlib, secrets, smtplib
from email.mime.text import MIMEText
from datetime import datetime, timedelta

def get_pg_conn():
    return psycopg2.connect(dsn=Config.DATABASE_URL, cursor_factory=RealDictCursor)

def hash_password(password: str) -> str:
    salt = "avcrm_secure_salt_v1"
    return hashlib.sha256((password + salt).encode()).hexdigest()

def verify_password(password: str, hash_val: str) -> bool:
    return hash_password(password) == hash_val

def get_user_by_email(email: str):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE email = %s AND is_active = TRUE", (email.lower(),))
    user = cur.fetchone()
    cur.close(); conn.close()
    return user

def get_all_users():
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, email, first_name, last_name, role, is_active FROM users WHERE is_active = TRUE ORDER BY last_name")
    users = cur.fetchall()
    cur.close(); conn.close()
    return users

def create_user(email: str, first_name: str, last_name: str, phone: str, password: str, role: str = "manager"):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO users (email, first_name, last_name, phone, password_hash, role, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) RETURNING id, email, first_name, last_name, role
    """, (email.lower(), first_name, last_name, phone, hash_password(password), role))
    user = cur.fetchone()
    conn.commit()
    cur.close(); conn.close()
    return user

def update_user_password(email: str, new_password: str):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("""
        UPDATE users SET password_hash = %s, updated_at = CURRENT_TIMESTAMP WHERE email = %s
    """, (hash_password(new_password), email.lower()))
    conn.commit()
    cur.close(); conn.close()

def update_user_role(user_id: int, role: str):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("UPDATE users SET role = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s", (role, user_id))
    conn.commit()
    cur.close(); conn.close()

def create_reset_token(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO password_resets (user_id, token, expires_at)
        VALUES (%s, %s, %s)
    """, (user_id, token, datetime.now() + timedelta(hours=1)))
    conn.commit()
    cur.close(); conn.close()
    return token

def verify_reset_token(token: str) -> dict:
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT pr.user_id, u.email
        FROM password_resets pr
        JOIN users u ON pr.user_id = u.id
        WHERE pr.token = %s AND pr.expires_at > NOW() AND pr.used = FALSE
    """, (token,))
    result = cur.fetchone()
    cur.close(); conn.close()
    return dict(result) if result else None

def consume_reset_token(token: str):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("UPDATE password_resets SET used = TRUE WHERE token = %s", (token,))
    conn.commit()
    cur.close(); conn.close()

def send_reset_email(email: str, token: str):
    if not Config.EMAIL_USER or not Config.EMAIL_PASS:
        print(f"⚠️ Email не настроен. Ссылка сброса: http://localhost:5000/reset/{token}")
        return True
    link = f"http://localhost:5000/reset/{token}"
    msg = MIMEText(f"Перейдите по ссылке для сброса пароля: {link}\nСсылка действует 1 час.")
    msg["Subject"] = "Сброс пароля — AVcrm"
    msg["From"] = Config.EMAIL_USER
    msg["To"] = email
    try:
        with smtplib.SMTP(Config.SMTP_SERVER, Config.SMTP_PORT) as server:
            server.starttls()
            server.login(Config.EMAIL_USER, Config.EMAIL_PASS)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"❌ Ошибка отправки письма: {e}")
        return False

def get_colleagues(current_email: str):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, email, first_name, last_name, phone, role
        FROM users
        WHERE email != %s AND is_active = TRUE
        ORDER BY last_name, first_name
    """, (current_email.lower(),))
    colleagues = cur.fetchall()
    cur.close(); conn.close()
    return colleagues