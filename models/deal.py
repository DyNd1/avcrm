import psycopg2
from psycopg2.extras import RealDictCursor
from config import Config

def get_pg_conn():
    return psycopg2.connect(dsn=Config.DATABASE_URL, cursor_factory=RealDictCursor)

def get_stages():
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, name, position FROM pipeline_stages ORDER BY position ASC")
    stages = cur.fetchall()
    cur.close(); conn.close()
    return stages

def get_deals_by_stage():
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT d.id, d.title, d.value, d.contact_email, d.manager_id, d.stage_id, s.name as stage_name,
               d.created_at, d.updated_at,
               u.first_name || ' ' || u.last_name as manager_name
        FROM deals d
        LEFT JOIN pipeline_stages s ON d.stage_id = s.id
        LEFT JOIN users u ON d.manager_id = u.id
        ORDER BY s.position ASC, d.updated_at DESC
    """)
    deals = cur.fetchall()
    cur.close(); conn.close()
    return deals

def create_deal(title, value=0, contact="", manager_id=None, stage_id=1):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO deals (title, value, contact_email, manager_id, stage_id) VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (title, float(value), contact, int(manager_id) if manager_id else None, int(stage_id))
    )
    deal_id = cur.fetchone()["id"]
    conn.commit(); cur.close(); conn.close()
    return deal_id

def update_deal(deal_id, title=None, value=None, contact=None, manager_id=None, stage_id=None):
    conn = get_pg_conn()
    cur = conn.cursor()
    fields, params = [], []
    if title is not None: fields.append("title=%s"); params.append(title)
    if value is not None: fields.append("value=%s"); params.append(float(value))
    if contact is not None: fields.append("contact_email=%s"); params.append(contact)
    if manager_id is not None: fields.append("manager_id=%s"); params.append(int(manager_id) if manager_id else None)
    if stage_id is not None: fields.append("stage_id=%s"); params.append(int(stage_id) if stage_id != "" else None)
    fields.append("updated_at=CURRENT_TIMESTAMP")
    params.append(deal_id)
    cur.execute(f"UPDATE deals SET {', '.join(fields)} WHERE id=%s", params)
    conn.commit(); cur.close(); conn.close()

def delete_deal(deal_id):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM deals WHERE id=%s", (deal_id,))
    conn.commit(); cur.close(); conn.close()

def create_stage(name, position=None):
    conn = get_pg_conn()
    cur = conn.cursor()
    if position is None:
        cur.execute("SELECT COALESCE(MAX(position), 0) + 1 as next_pos FROM pipeline_stages")
        position = cur.fetchone()["next_pos"]
    cur.execute("INSERT INTO pipeline_stages (name, position) VALUES (%s, %s) RETURNING id", (name.strip(), position))
    stage_id = cur.fetchone()["id"]
    conn.commit(); cur.close(); conn.close()
    return stage_id

def update_stage(stage_id, name):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("UPDATE pipeline_stages SET name=%s WHERE id=%s", (name.strip(), stage_id))
    conn.commit(); cur.close(); conn.close()

def delete_stage(stage_id):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("UPDATE deals SET stage_id=NULL WHERE stage_id=%s", (stage_id,))
    cur.execute("DELETE FROM pipeline_stages WHERE id=%s", (stage_id,))
    conn.commit(); cur.close(); conn.close()