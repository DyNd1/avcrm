from flask import Blueprint, request, jsonify, render_template, redirect, url_for, session, flash
from models.user import (get_user_by_email, create_user, verify_password, update_user_password,
                         create_reset_token, verify_reset_token, consume_reset_token, send_reset_email)
from models.chat import log_activity
from functools import wraps

auth_bp = Blueprint('auth', __name__)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_email" not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if not email or "@" not in email:
            flash("Введите корректный email", "error")
            return render_template("login.html", step="email", email=email)

        user = get_user_by_email(email)
        
        if user:
            password = request.form.get("password")
            if password and verify_password(password, user["password_hash"]):
                session["user_id"] = user["id"]
                session["user_email"] = user["email"]
                session["user_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
                log_activity(user["email"], "login_success")
                return redirect(url_for('dashboard'))
            else:
                return render_template("login.html", step="password", email=email, error="Неверный пароль" if password else None)
        else:
            return redirect(url_for('auth.register', email=email))
    
    return render_template("login.html", step="email")

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    prefill_email = request.args.get("email", "")
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        
        if not all([email, first_name, password, confirm]):
            flash("Заполните обязательные поля", "error")
            return render_template("register.html", email=prefill_email)
        if password != confirm:
            flash("Пароли не совпадают", "error")
            return render_template("register.html", email=prefill_email)
        if len(password) < 6:
            flash("Пароль должен быть не менее 6 символов", "error")
            return render_template("register.html", email=prefill_email)
        
        if get_user_by_email(email):
            flash("Пользователь с таким email уже существует", "error")
            return render_template("register.html", email=prefill_email)
        
        create_user(email, first_name, last_name, phone, password)
        log_activity(email, "user_registered")
        flash("✅ Регистрация успешна! Войдите в систему.", "success")
        return redirect(url_for('auth.login'))
    
    return render_template("register.html", email=prefill_email)

@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = get_user_by_email(email)
        if user:
            token = create_reset_token(user["id"])
            if send_reset_email(email, token):
                flash("✅ Инструкция по сбросу отправлена на почту", "success")
            else:
                flash("⚠️ Ошибка отправки. Ссылка доступна в логах сервера.", "warning")
        else:
            flash("✅ Если пользователь существует, инструкция отправлена", "success")
        return redirect(url_for('auth.login'))
    return render_template("forgot_password.html")

@auth_bp.route("/reset/<token>", methods=["GET", "POST"])
def reset_password(token):
    result = verify_reset_token(token)
    if not result:
        flash("❌ Ссылка недействительна или истекла", "error")
        return redirect(url_for('auth.login'))
    
    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if password != confirm or len(password) < 6:
            flash("Пароли не совпадают или слишком короткий", "error")
            return render_template("reset_password.html", token=token, email=result["email"])
        
        update_user_password(result["email"], password)
        consume_reset_token(token)
        flash("✅ Пароль изменён! Войдите с новым паролем.", "success")
        return redirect(url_for('auth.login'))
    
    return render_template("reset_password.html", token=token, email=result["email"])

@auth_bp.route("/logout")
def logout():
    if "user_email" in session:
        log_activity(session["user_email"], "logout")
    session.clear()
    return redirect(url_for('auth.login'))