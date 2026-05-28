import sqlite3
import os
from datetime import date

DB_PATH = 'projects.db'

VALID_PRIORITIES = {'高': 3, '中': 2, '低': 1}

def is_project_overdue(expected_delivery_date, stage):
    if stage == '验收交付':
        return False
    today = date.today().isoformat()
    return today > expected_delivery_date

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_name TEXT NOT NULL,
        project_name TEXT NOT NULL,
        stage TEXT NOT NULL,
        start_date TEXT NOT NULL,
        expected_delivery_date TEXT NOT NULL,
        contract_amount INTEGER NOT NULL,
        received_amount INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS todos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        task_name TEXT NOT NULL,
        priority TEXT NOT NULL,
        priority_num INTEGER NOT NULL,
        completed INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects (id)
    )
    ''')
    
    conn.commit()
    conn.close()

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def create_project(client_name, project_name, stage, start_date, expected_delivery_date, contract_amount):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO projects (client_name, project_name, stage, start_date, expected_delivery_date, contract_amount)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', (client_name, project_name, stage, start_date, expected_delivery_date, contract_amount))
    conn.commit()
    project_id = cursor.lastrowid
    conn.close()
    return project_id

def get_all_projects():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT p.*, 
           (SELECT COUNT(*) FROM todos t WHERE t.project_id = p.id AND t.completed = 0) as pending_todos,
           (SELECT COUNT(*) FROM todos t WHERE t.project_id = p.id) as total_todos
    FROM projects p
    ORDER BY p.created_at DESC
    ''')
    projects = [dict(row) for row in cursor.fetchall()]
    for p in projects:
        p['is_overdue'] = is_project_overdue(p['expected_delivery_date'], p['stage'])
    conn.close()
    return projects

def get_project(project_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM projects WHERE id = ?', (project_id,))
    project = cursor.fetchone()
    if project:
        project = dict(project)
        project['is_overdue'] = is_project_overdue(project['expected_delivery_date'], project['stage'])
    conn.close()
    return project if project else None

def update_project_stage(project_id, stage):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE projects SET stage = ? WHERE id = ?', (stage, project_id))
    conn.commit()
    conn.close()

def update_project_received(project_id, received_amount):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE projects SET received_amount = ? WHERE id = ?', (received_amount, project_id))
    conn.commit()
    conn.close()

def delete_project(project_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM todos WHERE project_id = ?', (project_id,))
    cursor.execute('DELETE FROM projects WHERE id = ?', (project_id,))
    conn.commit()
    conn.close()

def create_todo(project_id, task_name, priority):
    if priority not in VALID_PRIORITIES:
        raise ValueError(f'Invalid priority: {priority}. Must be one of: {list(VALID_PRIORITIES.keys())}')
    priority_num = VALID_PRIORITIES[priority]
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO todos (project_id, task_name, priority, priority_num)
    VALUES (?, ?, ?, ?)
    ''', (project_id, task_name, priority, priority_num))
    conn.commit()
    todo_id = cursor.lastrowid
    conn.close()
    return todo_id

def get_todos_by_project(project_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM todos WHERE project_id = ? ORDER BY completed ASC, priority_num DESC, created_at DESC', (project_id,))
    todos = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return todos

def toggle_todo(todo_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT completed FROM todos WHERE id = ?', (todo_id,))
    result = cursor.fetchone()
    if result:
        new_status = 0 if result['completed'] else 1
        cursor.execute('UPDATE todos SET completed = ? WHERE id = ?', (new_status, todo_id))
        conn.commit()
    conn.close()

def delete_todo(todo_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM todos WHERE id = ?', (todo_id,))
    conn.commit()
    conn.close()

def get_financial_summary():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT SUM(contract_amount) as total FROM projects WHERE stage != "验收交付"')
    in_hand = cursor.fetchone()['total'] or 0
    
    cursor.execute('SELECT SUM(contract_amount - received_amount) as total FROM projects WHERE stage = "验收交付"')
    delivered_pending = cursor.fetchone()['total'] or 0
    
    cursor.execute('SELECT SUM(received_amount) as total FROM projects')
    received = cursor.fetchone()['total'] or 0
    
    conn.close()
    return {
        'in_hand': in_hand,
        'delivered_pending': delivered_pending,
        'received': received
    }
