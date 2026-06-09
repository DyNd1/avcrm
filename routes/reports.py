from flask import Blueprint, request, jsonify, render_template, session, redirect, url_for, send_file, flash
from models.report import get_deals_report, get_tasks_report, get_manager_performance, get_raw_data
from models.user import get_user_by_email, update_user_role
from openpyxl import Workbook
from io import BytesIO
from functools import wraps
from datetime import datetime, timedelta

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')

# 🔒 Локальный декоратор авторизации
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_email" not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@reports_bp.route("/")
@login_required
def reports_page():
    user = get_user_by_email(session["user_email"])
    return render_template("reports.html", user=user)

@reports_bp.route("/api/summary")
@login_required
def api_summary():
    user = get_user_by_email(session["user_email"])
    if not user:
        return jsonify({"error": "User not found"}), 401

    end = request.args.get("end") or datetime.now().strftime("%Y-%m-%d")
    start = request.args.get("start") or (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    
    try:
        deals = get_deals_report(start, end, user.get("id"), user.get("role"))
        tasks = get_tasks_report(start, end, user.get("id"), user.get("role"))
        
        # Менеджер видит свою статистику, Админ - всех
        perf = []
        if user.get("role") == "admin":
            perf = get_manager_performance()
        
        return jsonify({
            "deals": [{"name": r["stage_name"], "count": r["count"], "total": float(r["total"])} for r in deals],
            "tasks": [{"status": r["status"], "count": r["count"]} for r in tasks],
            "managers": perf
        })
    except Exception as e:
        print(f"❌ Report error: {e}")
        return jsonify({"error": str(e)}), 500

@reports_bp.route("/export/<entity>")
@login_required
def export_data(entity):
    user = get_user_by_email(session["user_email"])
    if not user: return "Unauthorized", 401

    end = request.args.get("end") or datetime.now().strftime("%Y-%m-%d")
    start = request.args.get("start") or (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    
    entities = {
        "clients": {"cols": ["name", "company", "email", "phone", "source", "created_at"], "filters": {"date_range": [start, end]}},
        "deals": {"cols": ["title", "value", "contact_email", "created_at"], "filters": {"date_range": [start, end]}},
        "tasks": {"cols": ["title", "description", "due_date", "status", "created_at"], "filters": {"date_range": [start, end]}}
    }
    if entity not in entities: return "Not found", 404

    try:
        data = get_raw_data(entity, entities[entity]["cols"], entities[entity]["filters"], user.get("id"), user.get("role"))
        
        wb = Workbook()
        ws = wb.active
        ws.title = entity
        headers = [c.replace("_", " ").title() for c in entities[entity]["cols"]]
        ws.append(headers)
        
        # ✅ ИСПРАВЛЕНО: добавлен итератор "in data"
        for row in data:
            # Преобразуем Decimal и datetime в строки для Excel
            safe_row = []
            for v in row.values():
                if hasattr(v, 'isoformat'): 
                    safe_row.append(v.isoformat())
                elif isinstance(v, float): 
                    safe_row.append(v)
                else: 
                    safe_row.append(str(v))
            ws.append(safe_row)
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        return send_file(output, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", as_attachment=True, download_name=f"{entity}_report_{start}_{end}.xlsx")
    except Exception as e:
        print(f"❌ Export error: {e}")
        return str(e), 500