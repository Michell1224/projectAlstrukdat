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
        # [BARU] kolom perencanaan di tasks (tugas lama aman: nilainya NULL lalu dipakai nilai bawaan)
        if "estimated_hours" not in columns:
            conn.execute("ALTER TABLE tasks ADD COLUMN estimated_hours REAL")
        if "importance" not in columns:
            conn.execute("ALTER TABLE tasks ADD COLUMN importance INTEGER")
        # [BARU] jadwal kuliah per pengguna
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jadwal_kuliah (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                course TEXT NOT NULL,
                day TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                room TEXT,
                created_at TEXT NOT NULL
            )
        """)
        # [BARU] cache hari libur dari Nager.Date (data umum, bukan per pengguna)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS hari_libur (
                date TEXT NOT NULL,
                country_code TEXT NOT NULL,
                local_name TEXT NOT NULL,
                name TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                PRIMARY KEY (date, country_code)
            )
        """)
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


#  TASKS CRUD AHHH
def add_task(user_id, title, course, description, deadline, priority, estimated_hours=None, importance=None):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO tasks (title, course, description, deadline, priority, status, created_at, user_id,
                               estimated_hours, importance)
            VALUES (?, ?, ?, ?, ?, 'Belum selesai', ?, ?, ?, ?)
        """, (title.strip(), course.strip(), description.strip(), deadline.isoformat(),
              priority, datetime.now().isoformat(timespec="seconds"), user_id,
              estimated_hours, importance))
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

def update_task(user_id, task_id, title, course, description, deadline, priority, status,
                estimated_hours=None, importance=None):
    with get_connection() as conn:
        conn.execute("""
            UPDATE tasks SET title=?, course=?, description=?, deadline=?, priority=?, status=?,
                             estimated_hours=COALESCE(?, estimated_hours), importance=COALESCE(?, importance)
            WHERE id=? AND user_id=?
        """, (title.strip(), course.strip(), description.strip(), deadline.isoformat(),
              priority, status, estimated_hours, importance, int(task_id), user_id))
        conn.commit()

def delete_task(user_id, task_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (int(task_id), user_id))
        conn.commit()


# -------------------- [BARU] JADWAL KULIAH --------------------
def add_classes(user_id, rows):
    """Simpan jadwal kuliah. Baris yang sama persis (mata kuliah, hari, jam) dilewati."""
    inserted = skipped = 0
    now = datetime.now().isoformat(timespec="seconds")
    with get_connection() as conn:
        for r in rows:
            exists = conn.execute(
                """SELECT 1 FROM jadwal_kuliah WHERE user_id=? AND course=? COLLATE NOCASE
                   AND day=? AND start_time=? AND end_time=? LIMIT 1""",
                (user_id, r["course"], r["day"], r["start_time"], r["end_time"])
            ).fetchone()
            if exists:
                skipped += 1
                continue
            conn.execute(
                """INSERT INTO jadwal_kuliah (user_id, course, day, start_time, end_time, room, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_id, r["course"], r["day"], r["start_time"], r["end_time"], r.get("room") or "", now)
            )
            inserted += 1
        conn.commit()
    return inserted, skipped

def load_classes(user_id):
    with get_connection() as conn:
        df = pd.read_sql_query(
            """SELECT id, course, day, start_time, end_time, room FROM jadwal_kuliah
               WHERE user_id=?
               ORDER BY CASE day WHEN 'Senin' THEN 1 WHEN 'Selasa' THEN 2 WHEN 'Rabu' THEN 3
                                 WHEN 'Kamis' THEN 4 WHEN 'Jumat' THEN 5 WHEN 'Sabtu' THEN 6 ELSE 7 END,
                        start_time ASC, id ASC""",
            conn, params=(user_id,)
        )
    return df

def delete_class(user_id, class_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM jadwal_kuliah WHERE id=? AND user_id=?", (int(class_id), user_id))
        conn.commit()


# -------------------- [BARU] HARI LIBUR (CACHE API) --------------------
def replace_holidays(year, country, items):
    """Ganti seluruh data libur satu tahun dengan hasil terbaru dari API."""
    now = datetime.now().isoformat(timespec="seconds")
    with get_connection() as conn:
        conn.execute("DELETE FROM hari_libur WHERE country_code=? AND date LIKE ?", (country, f"{int(year)}-%"))
        conn.executemany(
            """INSERT OR REPLACE INTO hari_libur (date, country_code, local_name, name, fetched_at)
               VALUES (?, ?, ?, ?, ?)""",
            [(i["date"], country, i["local_name"], i["name"], now) for i in items]
        )
        conn.commit()

def load_holidays(year, country):
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT date, local_name, name, fetched_at FROM hari_libur WHERE country_code=? AND date LIKE ? ORDER BY date",
            conn, params=(country, f"{int(year)}-%")
        )
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"]).dt.date
    return df
