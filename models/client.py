import psycopg2
from psycopg2.extras import RealDictCursor, Json
from config import Config
import json
from models.chat import log_activity

def get_pg_conn():
    return psycopg2.connect(dsn=Config.DATABASE_URL, cursor_factory=RealDictCursor)

def get_clients(filters=None):
    """
    filters: dict or None
        - search: str (поиск по name/company/email/phone)
        - tag: str (поиск по тегу, регистронезависимый)
        - manager_id: int (фильтр по менеджеру)
    """
    conn = get_pg_conn()
    cur = conn.cursor()
    
    # Базовый запрос
    query = """
        SELECT c.id, c.name, c.company, c.email, c.phone, c.source, c.tags, c.manager_email, c.manager_id,
               c.created_at, c.updated_at,
               u.first_name || ' ' || u.last_name as manager_name,
               COUNT(d.id) as deals_count, COALESCE(SUM(d.value), 0) as total_value
        FROM clients c
        LEFT JOIN users u ON c.manager_id = u.id
        LEFT JOIN deals d ON c.email = d.contact_email
        WHERE 1=1
    """
    params = []
    
    # ✅ Безопасное добавление фильтров
    if filters:
        if filters.get("search"):
            s = f"%{filters['search']}%"
            query += " AND (LOWER(c.name) LIKE %s OR LOWER(c.company) LIKE %s OR LOWER(c.email) LIKE %s OR LOWER(c.phone) LIKE %s)"
            params.extend([s, s, s, s])
        
        if filters.get("tag"):
            query += " AND c.tags @> %s::jsonb"
            params.append(json.dumps([filters["tag"]]))
        
        if filters.get("manager_id") is not None:
            query += " AND c.manager_id = %s"
            params.append(int(filters["manager_id"]))
    
    query += " GROUP BY c.id, u.first_name, u.last_name ORDER BY c.updated_at DESC"
    
    try:
        cur.execute(query, params)
        clients = cur.fetchall()
        # ✅ Безопасная обработка JSON-тегов
        for c in clients:
            t = c.get('tags')
            if isinstance(t, str):
                try: c['tags'] = json.loads(t)
                except: c['tags'] = []
            elif t is None: 
                c['tags'] = []
        return clients
    finally:
        cur.close()
        conn.close()

def create_client(name, company="", email="", phone="", source="", tags=None, manager_id=None, manager_email=""):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO clients (name, company, email, phone, source, tags, manager_id, manager_email, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) RETURNING id
    """, (name, company, email, phone, source, Json(tags or []), int(manager_id) if manager_id else None, manager_email))
    cid = cur.fetchone()["id"]
    conn.commit()
    try:
        log_activity(None, "client_created", f"Клиент добавлен: {name}")
    except:
        pass
    cur.close(); conn.close()
    return cid

def update_client(cid, name=None, company=None, email=None, phone=None, source=None, tags=None, manager_id=None, manager_email=None):
    conn = get_pg_conn()
    cur = conn.cursor()
    fields, params = [], []
    
    if name is not None: fields.append("name=%s"); params.append(name)
    if company is not None: fields.append("company=%s"); params.append(company)
    if email is not None: fields.append("email=%s"); params.append(email)
    if phone is not None: fields.append("phone=%s"); params.append(phone)
    if source is not None: fields.append("source=%s"); params.append(source)
    if manager_id is not None: 
        fields.append("manager_id=%s")
        params.append(int(manager_id) if manager_id else None)
    if manager_email is not None: fields.append("manager_email=%s"); params.append(manager_email)
    if tags is not None: fields.append("tags=%s"); params.append(Json(tags))
    
    params.append(cid)
    if fields:
        cur.execute(f"UPDATE clients SET {', '.join(fields)}, updated_at=CURRENT_TIMESTAMP WHERE id=%s", params)
    conn.commit()
    cur.close(); conn.close()

def delete_client(cid):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM clients WHERE id=%s", (cid,))
    conn.commit()
    cur.close(); conn.close()

def get_client_activity(client_id, limit=50):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("SELECT type, content, created_at FROM client_activities WHERE client_id=%s ORDER BY created_at DESC LIMIT %s", (client_id, limit))
    acts = cur.fetchall()
    cur.close(); conn.close()
    return acts

def get_all_tags():
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT jsonb_array_elements_text(tags) as tag FROM clients WHERE tags IS NOT NULL AND tags != '[]'")
    tags = [row["tag"] for row in cur.fetchall()]
    cur.close(); conn.close()
    return tags