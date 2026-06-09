import psycopg2
from psycopg2.extras import RealDictCursor
from config import Config
from datetime import date, datetime

def get_pg_conn():
    return psycopg2.connect(dsn=Config.DATABASE_URL, cursor_factory=RealDictCursor)

def get_tasks(start_date=None, end_date=None, assignee_id=None, status=None):
    conn = get_pg_conn()
    cur = conn.cursor()
    query = """
        SELECT t.id, t.title, t.description, t.due_date, t.status,
               t.assignee_id, t.creator_id, t.created_at, t.updated_at,
               u_assign.first_name || ' ' || u_assign.last_name as assignee_name,
               u_creator.first_name || ' ' || u_creator.last_name as creator_name
        FROM tasks t
        LEFT JOIN users u_assign ON t.assignee_id = u_assign.id
        LEFT JOIN users u_creator ON t.creator_id = u_creator.id
        WHERE 1=1
    """
    params = []
    if start_date: query += " AND t.due_date >= %s"; params.append(start_date)
    if end_date: query += " AND t.due_date <= %s"; params.append(end_date)
    if assignee_id: query += " AND t.assignee_id = %s"; params.append(assignee_id)
    if status: query += " AND t.status = %s"; params.append(status)
    query += " ORDER BY t.due_date ASC, t.created_at DESC"
    
    cur.execute(query, params)
    tasks = cur.fetchall()
    
    # ✅ АВТОМАТИЧЕСКАЯ ПОМЕТКА "ПРОСРОЧЕНО"
    today = date.today()
    for t in tasks:  # <-- ИСПРАВЛЕНО
        due = t.get('due_date')
        if due:
            # Приводим к объекту date
            if isinstance(due, datetime): due = due.date()
            elif isinstance(due, str):
                try: due = date.fromisoformat(due.split('T')[0])
                except: pass
            
            # Если срок прошёл и задача не выполнена → статус overdue
            if due < today and t.get('status') != 'done':
                t['status'] = 'overdue'
                
        # Форматируем даты для JSON
        t['due_date'] = t['due_date'].isoformat() if hasattr(t['due_date'], 'isoformat') else str(t['due_date'])
        t['created_at'] = t['created_at'].isoformat() if hasattr(t['created_at'], 'isoformat') else str(t['created_at'])
        t['updated_at'] = t['updated_at'].isoformat() if hasattr(t['updated_at'], 'isoformat') else str(t['updated_at'])
        
    cur.close(); conn.close()
    return tasks

def create_task(title, description, due_date, assignee_id, creator_id, status='new'):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO tasks (title, description, due_date, assignee_id, creator_id, status)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
    """, (title, description, due_date, assignee_id, creator_id, status))
    tid = cur.fetchone()['id']
    conn.commit(); cur.close(); conn.close()
    return tid

def update_task(task_id, **kwargs):
    conn = get_pg_conn()
    cur = conn.cursor()
    fields, params = [], []
    allowed = ['title', 'description', 'due_date', 'assignee_id', 'status']
    for k, v in kwargs.items():
        if k in allowed and v is not None:
            fields.append(f"{k}=%s")
            params.append(v)
    params.append(task_id)
    if fields:
        cur.execute(f"UPDATE tasks SET {', '.join(fields)}, updated_at=CURRENT_TIMESTAMP WHERE id=%s", params)
    conn.commit(); cur.close(); conn.close()

def delete_task(task_id):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE id=%s", (task_id,))
    conn.commit(); cur.close(); conn.close()