from flask import Blueprint, request, jsonify, render_template, session, redirect, url_for, send_file
from models.client import get_clients, create_client, update_client, delete_client, get_client_activity, get_all_tags
from models.user import get_user_by_email, get_colleagues
from functools import wraps
import csv, io

clients_bp = Blueprint('clients', __name__, url_prefix='/clients')

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_email" not in session: 
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@clients_bp.route("/")
@login_required
def clients_page():
    user = get_user_by_email(session["user_email"])
    colleagues = get_colleagues(session["user_email"])
    managers = [{"id": user["id"], "email": user["email"], "name": f"{user.get('first_name','')} {user.get('last_name','')}".strip()}] + colleagues
    all_tags = get_all_tags()
    return render_template("clients.html", 
                          email=session["user_email"], 
                          user_id=user["id"], 
                          managers=managers,
                          all_tags=all_tags)

@clients_bp.route("/api", methods=["GET"], endpoint="get_clients_api")
@login_required
def api_get_clients():
    try:
        search = request.args.get("search", "").strip()
        tag = request.args.get("tag", "").strip()
        manager_id = request.args.get("manager_id", "").strip()
        
        # ✅ Передаём в модель только непустые фильтры
        filters = {}
        if search: filters["search"] = search.lower()
        if tag: filters["tag"] = tag.lower()
        if manager_id:
            try: filters["manager_id"] = int(manager_id)
            except ValueError: pass
        
        # ✅ Если фильтров нет — передаём None, а не пустой dict
        result = get_clients(filters if filters else None)
        return jsonify(result)
    except Exception as e:
        import logging
        logging.error(f"API get_clients error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

@clients_bp.route("/api/tags", methods=["GET"])
@login_required
def api_get_tags():
    try:
        return jsonify(get_all_tags())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@clients_bp.route("/api", methods=["POST"])
@login_required
def api_create_client():
    try:
        data = request.json
        user = get_user_by_email(session["user_email"])
        return jsonify({"id": create_client(
            name=data.get("name"), company=data.get("company"), email=data.get("email"),
            phone=data.get("phone"), source=data.get("source"), tags=data.get("tags"),
            manager_id=data.get("manager_id", user["id"]), manager_email=data.get("manager_email", session["user_email"])
        )}), 201
    except Exception as e:
        import logging
        logging.error(f"API create_client error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 400

@clients_bp.route("/api/<int:cid>", methods=["PATCH"])
@login_required
def api_update_client(cid):
    try:
        data = request.json
        update_client(cid, 
            name=data.get("name"), company=data.get("company"), email=data.get("email"),
            phone=data.get("phone"), source=data.get("source"), tags=data.get("tags"),
            manager_id=data.get("manager_id"), manager_email=data.get("manager_email")
        )
        return jsonify({"status": "ok"})
    except Exception as e:
        import logging
        logging.error(f"API update_client error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 400

@clients_bp.route("/api/<int:cid>", methods=["DELETE"])
@login_required
def api_delete_client(cid):
    try:
        delete_client(cid)
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@clients_bp.route("/api/<int:cid>/activity", methods=["GET"])
@login_required
def api_get_activity(cid):
    try:
        return jsonify(get_client_activity(cid))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@clients_bp.route("/export", methods=["GET"])
@login_required
def export_csv():
    try:
        user = get_user_by_email(session["user_email"])
        # ✅ Безопасная фильтрация для экспорта
        filters = None
        if user.get("role") != "admin":
            filters = {"manager_id": user["id"]}
        clients = get_clients(filters)
        
        si = io.StringIO()
        w = csv.writer(si)
        w.writerow(["ID", "Имя", "Компания", "Email", "Телефон", "Источник", "Теги", "Менеджер", "Сделок", "Сумма"])
        for c in clients:
            w.writerow([
                c["id"], c["name"], c["company"], c["email"], c["phone"], c["source"], 
                ", ".join(c.get("tags", [])), c.get("manager_name") or c["manager_email"], 
                c["deals_count"], c["total_value"]
            ])
        output = io.BytesIO(si.getvalue().encode("utf-8"))
        return send_file(output, mimetype="text/csv", as_attachment=True, download_name="clients.csv")
    except Exception as e:
        import logging
        logging.error(f"Export error: {e}", exc_info=True)
        return f"Export error: {e}", 500