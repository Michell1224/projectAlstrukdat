import sqlite3
from datetime import datetime

import pandas as pd

from config import DB_PATH
from security import hash_password, verify_password


# -------------------- KONEKSI & SKEMA --------------------
def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                course TEXT NOT NULL,
                description TEXT,
                deadline TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Belum selesai',
                created_at TEXT NOT NULL,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        columns = [row[1] for row in conn.execute("PRAGMA table_info(tasks)").fetchall()]
        if "user_id" not in columns:
            conn.execute("ALTER TABLE tasks ADD COLUMN user_id INTEGER REFERENCES users(id)")
        conn.commit()


# -------------------- USERS --------------------
def register_user(full_name, username, email, password):
    try:
        with get_connection() as conn:
            cur = conn.execute(
                """INSERT INTO users (full_name, username, email, password_hash, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (full_name.strip(), username.strip(), email.strip().lower(),
                 hash_password(password), datetime.now().isoformat(timespec="seconds"))
            )
            user_id = cur.lastrowid
            
            user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if user_count == 1:
                conn.execute("UPDATE tasks SET user_id=? WHERE user_id IS NULL", (user_id,))
            conn.commit()
        return True, "Akun berhasil dibuat. Silakan login."
    except sqlite3.IntegrityError:
        return False, "Username atau email sudah digunakan."

def authenticate(username_or_email, password):
    with get_connection() as conn:
        row = conn.execute(
            """SELECT id, full_name, username, email, password_hash
               FROM users WHERE username=? COLLATE NOCASE OR email=? COLLATE NOCASE""",
            (username_or_email.strip(), username_or_email.strip())
        ).fetchone()
    if row and verify_password(password, row[4]):
        return {"id": row[0], "full_name": row[1], "username": row[2], "email": row[3]}
    return None


# -------------------- TASKS (CRUD) --------------------
def add_task(user_id, title, course, description, deadline, priority):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO tasks (title, course, description, deadline, priority, status, created_at, user_id)
            VALUES (?, ?, ?, ?, ?, 'Belum selesai', ?, ?)
        """, (title.strip(), course.strip(), description.strip(), deadline.isoformat(),
              priority, datetime.now().isoformat(timespec="seconds"), user_id))
        conn.commit()

def load_tasks(user_id):
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT * FROM tasks WHERE user_id=? ORDER BY deadline ASC, id DESC",
            conn, params=(user_id,)
        )
    if not df.empty:
        df["deadline"] = pd.to_datetime(df["deadline"]).dt.date
    return df

def update_task(user_id, task_id, title, course, description, deadline, priority, status):
    with get_connection() as conn:
        conn.execute("""
            UPDATE tasks SET title=?, course=?, description=?, deadline=?, priority=?, status=?
            WHERE id=? AND user_id=?
        """, (title.strip(), course.strip(), description.strip(), deadline.isoformat(),
              priority, status, int(task_id), user_id))
        conn.commit()

def delete_task(user_id, task_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (int(task_id), user_id))
        conn.commit()
