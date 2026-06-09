from flask import Blueprint, request, jsonify, render_template, session, redirect, url_for
from models.task import get_tasks, create_task, update_task, delete_task
from models.user import get_colleagues, get_user_by_email
from functools import wraps

tasks_bp = Blueprint('tasks', __name__, url_prefix='/tasks')

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_email" not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@tasks_bp.route("/")
@login_required
def tasks_page():
    user = get_user_by_email(session["user_email"])
    colleagues = get_colleagues(session["user_email"])
    
    # ✅ Добавляем текущего пользователя в начало списка исполнителей
    assignees = [{
        "id": user["id"],
        "first_name": user.get("first_name", ""),
        "last_name": user.get("last_name", ""),
        "is_me": True
    }] + colleagues
    
    return render_template("tasks.html",
                           user_email=session["user_email"],
                           user_id=user["id"],
                           assignees=assignees)

@tasks_bp.route("/api", methods=["GET"])
@login_required
def api_get_tasks():
    start = request.args.get("start")
    end = request.args.get("end")
    assignee = request.args.get("assignee")
    status = request.args.get("status")
    tasks = get_tasks(start, end, assignee if assignee else None, status if status else None)
    return jsonify(tasks)

@tasks_bp.route("/api", methods=["POST"])
@login_required
def api_create_task():
    data = request.json
    user = get_user_by_email(session["user_email"])
    tid = create_task(
        title=data.get("title"),
        description=data.get("description", ""),
        due_date=data.get("due_date"),
        assignee_id=data.get("assignee_id", user["id"]),
        creator_id=user["id"],
        status=data.get("status", "new")
    )
    return jsonify({"id": tid}), 201

@tasks_bp.route("/api/<int:task_id>", methods=["PATCH"])
@login_required
def api_update_task(task_id):
    update_task(task_id, **request.json)
    return jsonify({"status": "ok"})

@tasks_bp.route("/api/<int:task_id>", methods=["DELETE"])
@login_required
def api_delete_task(task_id):
    delete_task(task_id)
    return jsonify({"status": "ok"})