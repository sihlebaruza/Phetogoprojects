import os
from datetime import datetime
from zoneinfo import ZoneInfo

import psycopg

DATABASE_URL = os.environ["DATABASE_URL"]


def today():
    return datetime.now(ZoneInfo("Africa/Johannesburg")).date().isoformat()


def run(query, params=(), fetch=None):
    # The "with" block commits and closes the connection
    with psycopg.connect(DATABASE_URL) as conn:
        cur = conn.execute(query, params)
        if fetch == "all":
            return cur.fetchall()
        if fetch == "one":
            return cur.fetchone()


def init_db():
    run('''
        CREATE TABLE IF NOT EXISTS tasks (
            id SERIAL PRIMARY KEY,
            client TEXT NOT NULL,
            description TEXT NOT NULL,
            assigned_to TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            date_created TEXT NOT NULL
        )
    ''')


def get_tasks(search=None, status_filter=None):
    query = "SELECT * FROM tasks WHERE 1=1"
    params = []
    if search:
        query += " AND (client ILIKE %s OR description ILIKE %s)"
        params.extend([f"%{search}%", f"%{search}%"])
    if status_filter and status_filter != "All":
        query += " AND status = %s"
        params.append(status_filter)
    query += " ORDER BY id DESC"
    return run(query, params, fetch="all")


def add_task(client, description, assigned_to):
    run(
        "INSERT INTO tasks (client, description, assigned_to, date_created) "
        "VALUES (%s, %s, %s, %s)",
        (client, description, assigned_to, today()),
    )


def update_task_status(task_id, status):
    run("UPDATE tasks SET status = %s WHERE id = %s", (status, task_id))


def edit_task(task_id, client, description, assigned_to, status):
    run(
        "UPDATE tasks SET client = %s, description = %s, assigned_to = %s, "
        "status = %s WHERE id = %s",
        (client, description, assigned_to, status, task_id),
    )


def delete_task(task_id):
    run("DELETE FROM tasks WHERE id = %s", (task_id,))


def get_task_by_id(task_id):
    return run("SELECT * FROM tasks WHERE id = %s", (task_id,), fetch="one")


def get_report():
    day = today()
    rows = run(
        "SELECT status, COUNT(*) FROM tasks WHERE date_created = %s GROUP BY status",
        (day,),
        fetch="all",
    )
    counts = dict(rows)
    return {
        "total": sum(counts.values()),
        "completed": counts.get("Completed", 0),
        "pending": counts.get("Pending", 0),
        "in_progress": counts.get("In Progress", 0),
        "date": day,
    }
