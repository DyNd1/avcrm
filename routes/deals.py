from flask import Blueprint, request, jsonify, render_template, session, redirect, url_for
from models.deal import (get_stages, get_deals_by_stage, create_deal, update_deal, 
                         delete_deal, create_stage, update_stage, delete_stage)
from models.client import get_clients
from models.user import get_user_by_email, get_colleagues
from functools import wraps

deals_bp = Blueprint('deals', __name__, url_prefix='/deals')

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_email" not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@deals_bp.route("/")
@login_required
def deals_page():
    user = get_user_by_email(session["user_email"])
    colleagues = get_colleagues(session["user_email"])
    managers = [{"id": user["id"], "email": user["email"], "name": f"{user.get('first_name','')} {user.get('last_name','')}".strip()}] + colleagues
    
    # ✅ Получаем список клиентов для выпадающего списка
    clients_list = get_clients()
    
    return render_template("deals.html", 
                          email=session["user_email"], 
                          user_id=user["id"], 
                          managers=managers,
                          clients_list=clients_list)

@deals_bp.route("/api/data", methods=["GET"])
@login_required
def api_data():
    return jsonify({"stages": get_stages(), "deals": get_deals_by_stage()})

@deals_bp.route("/api/deal", methods=["POST"])
@login_required
def api_create_deal():
    data = request.json
    user = get_user_by_email(session["user_email"])
    return jsonify({"id": create_deal(
        title=data.get("title"), value=data.get("value", 0), 
        contact=data.get("contact"),  # email клиента
        manager_id=data.get("manager_id", user["id"]),
        stage_id=data.get("stage_id", 1)
    )}), 201

@deals_bp.route("/api/deal/<int:deal_id>", methods=["PATCH"])
@login_required
def api_update_deal(deal_id):
    try:
        data = request.json
        update_deal(deal_id, 
            title=data.get("title"), value=data.get("value"), 
            contact=data.get("contact"), manager_id=data.get("manager_id"), stage_id=data.get("stage_id")
        )
        return jsonify({"status": "ok"})
    except Exception as e:
        import logging
        logging.error(f"Update deal error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 400

@deals_bp.route("/api/deal/<int:deal_id>", methods=["DELETE"])
@login_required
def api_delete_deal(deal_id):
    delete_deal(deal_id)
    return jsonify({"status": "ok"})

@deals_bp.route("/api/deal/<int:deal_id>/stage", methods=["PATCH"])
@login_required
def api_move_deal(deal_id):
    update_deal(deal_id, stage_id=request.json.get("stage_id"))
    return jsonify({"status": "ok"})

@deals_bp.route("/api/stage", methods=["POST"])
@login_required
def api_create_stage():
    return jsonify({"id": create_stage(request.json.get("name"))}), 201

@deals_bp.route("/api/stage/<int:stage_id>", methods=["PATCH"])
@login_required
def api_update_stage(stage_id):
    update_stage(stage_id, request.json.get("name"))
    return jsonify({"status": "ok"})

@deals_bp.route("/api/stage/<int:stage_id>", methods=["DELETE"])
@login_required
def api_delete_stage(stage_id):
    delete_stage(stage_id)
    return jsonify({"status": "ok"})