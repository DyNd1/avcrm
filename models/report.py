import psycopg2
from psycopg2.extras import RealDictCursor
from config import Config

def get_pg_conn():
    return psycopg2.connect(dsn=Config.DATABASE_URL, cursor_factory=RealDictCursor)

def get_deals_report(start_date, end_date, user_id=None, role=None):
    conn = get_pg_conn()
    cur = conn.cursor()
    base_query = """
        SELECT s.name as stage_name, COUNT(d.id) as count, COALESCE(SUM(d.value), 0) as total
        FROM pipeline_stages s
        LEFT JOIN deals d ON s.id = d.stage_id AND d.created_at BETWEEN %s AND %s
    """
    params = [start_date, end_date]
    # ✅ Менеджер видит только свои сделки по полю manager_id
    if role != "admin" and user_id:
        base_query += " AND d.manager_id = %s"
        params.append(user_id)
    base_query += " GROUP BY s.name, s.position ORDER BY s.position"
    cur.execute(base_query, params)
    stages = cur.fetchall()
    cur.close(); conn.close()
    return stages

def get_tasks_report(start_date, end_date, user_id=None, role=None):
    conn = get_pg_conn()
    cur = conn.cursor()
    base_query = """
        SELECT t.status, COUNT(t.id) as count
        FROM tasks t
        WHERE t.due_date BETWEEN %s AND %s
    """
    params = [start_date, end_date]
    if role != "admin" and user_id:
        base_query += " AND t.assignee_id = %s"
        params.append(user_id)
    base_query += " GROUP BY t.status"
    cur.execute(base_query, params)
    tasks = cur.fetchall()
    cur.close(); conn.close()
    return tasks

def get_manager_performance():
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT u.id, u.first_name, u.last_name, 
               COUNT(CASE WHEN t.status='done' THEN 1 END) as completed_tasks,
               COUNT(CASE WHEN t.status!='done' THEN 1 END) as pending_tasks,
               COALESCE(SUM(CASE WHEN s.name='Закрыто' THEN d.value ELSE 0 END), 0) as revenue
        FROM users u
        LEFT JOIN tasks t ON u.id = t.assignee_id
        LEFT JOIN deals d ON u.id = d.manager_id
        LEFT JOIN pipeline_stages s ON d.stage_id = s.id
        WHERE u.is_active = TRUE
        GROUP BY u.id, u.first_name, u.last_name
        ORDER BY revenue DESC
    """)
    perf = cur.fetchall()
    cur.close(); conn.close()
    return perf

def get_raw_data(table, columns, filters=None, user_id=None, role=None):
    conn = get_pg_conn()
    cur = conn.cursor()
    query = f"SELECT {', '.join(columns)} FROM {table}"
    params = []
    if filters:
        clauses = []
        for k, v in filters.items():
            if k == "date_range":
                clauses.append("created_at BETWEEN %s AND %s")
                params.extend(v)
        # ✅ Фильтрация по менеджеру для сделок и задач
        if role != "admin" and user_id and table == "deals":
            clauses.append("manager_id = %s")
            params.append(user_id)
        if role != "admin" and user_id and table == "tasks":
            clauses.append("assignee_id = %s")
            params.append(user_id)
        if clauses: query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY created_at DESC"
    cur.execute(query, params)
    data = cur.fetchall()
    cur.close(); conn.close()
    return data