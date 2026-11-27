import hashlib
import hmac
import secrets
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "studybuddy.db"

st.set_page_config(page_title="StudyBuddy", page_icon="📚", layout="wide")

# -------------------- STYLE --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #F5F7FC; }
[data-testid="stSidebar"] { background: linear-gradient(180deg,#172554 0%,#312E81 100%); }
[data-testid="stSidebar"] * { color: #F8FAFC !important; }
.brand { font-size:27px; font-weight:800; color:white; padding:8px 0 2px; }
.brand-sub { color:#C7D2FE; font-size:12px; margin-bottom:24px; }
.hero { background:linear-gradient(115deg,#4F46E5,#7C3AED 55%,#A855F7); padding:27px 30px; border-radius:22px; color:white; margin-bottom:22px; box-shadow:0 12px 30px rgba(79,70,229,.18); }
.hero h1 { color:white; font-size:29px; margin:0 0 5px; }
.hero p { color:#EDE9FE; margin:0; font-size:14px; }
.metric-card { background:white; border:1px solid #E8EAF4; border-radius:18px; padding:18px 20px; box-shadow:0 4px 14px rgba(31,41,55,.035); min-height:108px; }
.metric-label { color:#64748B; font-size:13px; font-weight:600; }
.metric-value { color:#172554; font-size:30px; font-weight:800; margin-top:5px; }
.metric-note { color:#94A3B8; font-size:11px; margin-top:2px; }
.section-title { color:#172554; font-size:19px; font-weight:800; margin:8px 0 12px; }
div[data-testid="stForm"] { background:white; padding:20px; border:1px solid #E8EAF4; border-radius:18px; }
.stButton > button, div[data-testid="stFormSubmitButton"] > button { border-radius:11px; border:0; font-weight:700; background:linear-gradient(90deg,#4F46E5,#7C3AED); color:white; }
.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover { color:white; filter:brightness(1.06); }
.auth-wrap { max-width:560px; margin: 35px auto; background:white; padding:30px; border:1px solid #E8EAF4; border-radius:22px; box-shadow:0 10px 35px rgba(31,41,55,.06); }
</style>
""", unsafe_allow_html=True)

# -------------------- DATABASE --------------------
def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return salt.hex() + "$" + digest.hex()

def verify_password(password, stored_hash):
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        candidate = hash_password(password, bytes.fromhex(salt_hex)).split("$", 1)[1]
        return hmac.compare_digest(candidate, digest_hex)
    except (ValueError, TypeError):
        return False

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

init_db()

# -------------------- AUTENTIFIKASI --------------------
if "user" not in st.session_state:
    st.session_state.user = None
if "auth_page" not in st.session_state:
    st.session_state.auth_page = "Login"

def show_auth():
    st.markdown('<div class="auth-wrap">', unsafe_allow_html=True)
    st.markdown("<h1 style='text-align:center;color:#312E81'>📚 StudyBuddy</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#64748B'>Jadwal Beres, Hidup lebih lega</p>", unsafe_allow_html=True)

    tab_login, tab_register = st.tabs(["Login", "Register"])

    with tab_login:
        with st.form("login_form"):
            identity = st.text_input("Username atau email", placeholder="Masukkan username/email")
            password = st.text_input("Password", type="password", placeholder="Masukkan password")
            submit = st.form_submit_button("Login", use_container_width=True)
            if submit:
                if not identity.strip() or not password:
                    st.error("Username/email dan password wajib diisi.")
                else:
                    user = authenticate(identity, password)
                    if user:
                        st.session_state.user = user
                        st.success("Login berhasil!")
                        st.rerun()
                    else:
                        st.error("Akun tidak ditemukan atau password salah.")

    with tab_register:
        with st.form("register_form", clear_on_submit=True):
            full_name = st.text_input("Nama lengkap")
            username = st.text_input("Username")
            email = st.text_input("Email")
            new_password = st.text_input("Password", type="password")
            confirm_password = st.text_input("Konfirmasi password", type="password")
            submit_register = st.form_submit_button("Buat Akun", use_container_width=True)
            if submit_register:
                if not all([full_name.strip(), username.strip(), email.strip(), new_password, confirm_password]):
                    st.error("Semua kolom wajib diisi.")
                elif "@" not in email or "." not in email.split("@")[-1]:
                    st.error("Masukkan alamat email yang valid.")
                elif len(username.strip()) < 3:
                    st.error("Username minimal 3 karakter.")
                elif len(new_password) < 8:
                    st.error("Password minimal 8 karakter.")
                elif new_password != confirm_password:
                    st.error("Konfirmasi password tidak sama.")
                else:
                    ok, message = register_user(full_name, username, email, new_password)
                    if ok:
                        st.success(message)
                    else:
                        st.error(message)
    st.markdown("</div>", unsafe_allow_html=True)

if st.session_state.user is None:
    show_auth()
    st.stop()

# -------------------- APK UTAMANYA --------------------
user = st.session_state.user
today = date.today()

with st.sidebar:
    st.markdown('<div class="brand">📚 StudyBuddy</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">Jadwal Beres, Hidup lebih lega</div>', unsafe_allow_html=True)
    st.markdown(f"**Halo, {user['full_name']}!**")
    page = st.radio("NAVIGASI", ["🏠 Dashboard", "➕ Tambah Tugas", "🗂️ Kelola Tugas"])
    st.markdown("---")
    if st.button("Keluar / Logout", use_container_width=True):
        st.session_state.user = None
        st.rerun()

tasks = load_tasks(user["id"])

# -------------------- BAGIAN DASHBOARD --------------------
if page == "🏠 Dashboard":
    st.markdown(f'<div class="hero"><h1>Halo, {user["full_name"]}! 👋</h1><p>Jadwal Beres, Hidup lebih lega.</p></div>', unsafe_allow_html=True)
    total = len(tasks)
    completed = int((tasks["status"] == "Selesai").sum()) if total else 0
    pending = total - completed
    overdue = int(((tasks["deadline"] < today) & (tasks["status"] != "Selesai")).sum()) if total else 0

    cols = st.columns(4)
    metrics = [
        ("📌 Total Tugas", total, "Semua tugas tercatat"),
        ("✅ Selesai", completed, "Tugas sudah diselesaikan"),
        ("⏳ Belum Selesai", pending, "Tugas yang masih berjalan"),
        ("⚠️ Terlambat", overdue, "Melewati deadline"),
    ]
    for col, (label, value, note) in zip(cols, metrics):
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    left, right = st.columns([1.1, 1])
    with left:
        st.markdown('<div class="section-title">📋 Tugas Terdekat</div>', unsafe_allow_html=True)
        if tasks.empty:
            st.info("Belum ada tugas. Tambahkan tugas melalui menu Tambah Tugas.")
        else:
            upcoming = tasks[tasks["status"] != "Selesai"].sort_values("deadline").head(6)
            if upcoming.empty:
                st.success("Semua tugas sudah selesai. Kerja bagus!")
            else:
                view = upcoming[["title", "course", "deadline", "priority", "status"]].rename(columns={
                    "title":"Nama Tugas", "course":"Mata Kuliah", "deadline":"Deadline",
                    "priority":"Prioritas", "status":"Status"})
                st.dataframe(view, use_container_width=True, hide_index=True)
    with right:
        st.markdown('<div class="section-title">📊 Status Tugas</div>', unsafe_allow_html=True)
        if tasks.empty:
            st.info("Grafik muncul setelah ada tugas.")
        else:
            counts = tasks["status"].value_counts().rename_axis("Status").reset_index(name="Jumlah")
            fig = px.pie(counts, names="Status", values="Jumlah", hole=.62,
                         color_discrete_sequence=["#6366F1", "#22C55E", "#F59E0B"])
            fig.update_layout(margin=dict(t=8,b=8,l=8,r=8), paper_bgcolor="rgba(0,0,0,0)", height=260, legend_title_text="")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown('<div class="section-title">🎯 Tugas berdasarkan Prioritas</div>', unsafe_allow_html=True)
    if not tasks.empty:
        order = ["Tinggi", "Sedang", "Rendah"]
        counts = tasks["priority"].value_counts().reindex(order, fill_value=0).rename_axis("Prioritas").reset_index(name="Jumlah")
        fig = px.bar(counts, x="Prioritas", y="Jumlah", text="Jumlah", color="Prioritas",
                     color_discrete_map={"Tinggi":"#F97316","Sedang":"#6366F1","Rendah":"#14B8A6"})
        fig.update_layout(showlegend=False, height=270, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", yaxis_title="Jumlah Tugas", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

# -------------------- BAGIAN TAMBAH TUGAS --------------------
elif page == "➕ Tambah Tugas":
    st.markdown('<div class="hero"><h1>Tambah Tugas Baru ✨</h1><p>Catat tugas kuliahmu supaya tidak ada deadline yang terlewat.</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📝 Informasi Tugas</div>', unsafe_allow_html=True)
    with st.form("add_task_form", clear_on_submit=True):
        title = st.text_input("Nama tugas *", placeholder="Contoh: Membuat laporan praktikum")
        course = st.text_input("Mata kuliah *", placeholder="Contoh: Algoritma dan Struktur Data")
        description = st.text_area("Deskripsi (opsional)", height=90)
        c1, c2 = st.columns(2)
        with c1:
            deadline = st.date_input("Deadline *", value=today + timedelta(days=7), min_value=today, format="DD/MM/YYYY")
        with c2:
            priority = st.selectbox("Prioritas *", ["Tinggi", "Sedang", "Rendah"])
        submitted = st.form_submit_button("💾 Simpan Tugas", use_container_width=True)
        if submitted:
            if not title.strip() or not course.strip():
                st.error("Nama tugas dan mata kuliah wajib diisi.")
            else:
                add_task(user["id"], title, course, description, deadline, priority)
                st.success(f"Tugas **{title}** berhasil disimpan!")
                st.rerun()

# -------------------- BAGIAN KELOLA TUGAS --------------------
elif page == "🗂️ Kelola Tugas":
    st.markdown('<div class="hero"><h1>Kelola Tugas 🗂️</h1><p>Edit informasi, ubah status, atau hapus tugas yang sudah tidak diperlukan.</p></div>', unsafe_allow_html=True)
    if tasks.empty:
        st.info("Belum ada tugas untuk dikelola. Tambahkan tugas terlebih dahulu.")
    else:
        search = st.text_input("🔎 Cari tugas atau mata kuliah", placeholder="Ketik kata kunci...")
        filtered = tasks.copy()
        if search.strip():
            mask = filtered["title"].str.contains(search, case=False, na=False) | filtered["course"].str.contains(search, case=False, na=False)
            filtered = filtered[mask]

        st.dataframe(filtered[["id","title","course","deadline","priority","status"]].rename(columns={
            "id":"ID", "title":"Nama Tugas", "course":"Mata Kuliah", "deadline":"Deadline",
            "priority":"Prioritas", "status":"Status"}), use_container_width=True, hide_index=True)

        st.markdown('<div class="section-title">✏️ Edit atau Hapus Tugas</div>', unsafe_allow_html=True)
        if filtered.empty:
            st.warning("Tidak ada tugas yang cocok dengan pencarian.")
        else:
            options = {f'#{int(row.id)} · {row.title} ({row.course})': int(row.id) for row in filtered.itertuples()}
            selected_label = st.selectbox("Pilih tugas", list(options.keys()))
            selected_id = options[selected_label]
            row = tasks[tasks["id"] == selected_id].iloc[0]

            with st.form("edit_task_form"):
                new_title = st.text_input("Nama tugas", value=row["title"])
                new_course = st.text_input("Mata kuliah", value=row["course"])
                new_description = st.text_area("Deskripsi", value=row["description"] or "")
                c1, c2 = st.columns(2)
                with c1:
                    new_deadline = st.date_input("Deadline", value=row["deadline"], format="DD/MM/YYYY")
                with c2:
                    priorities = ["Tinggi", "Sedang", "Rendah"]
                    new_priority = st.selectbox("Prioritas", priorities, index=priorities.index(row["priority"]))
                statuses = ["Belum selesai", "Sedang dikerjakan", "Selesai"]
                current_status = row["status"] if row["status"] in statuses else "Belum selesai"
                new_status = st.selectbox("Status", statuses, index=statuses.index(current_status))
                save = st.form_submit_button("💾 Simpan Perubahan", use_container_width=True)
                if save:
                    if not new_title.strip() or not new_course.strip():
                        st.error("Nama tugas dan mata kuliah tidak boleh kosong.")
                    else:
                        update_task(user["id"], selected_id, new_title, new_course, new_description,
                                    new_deadline, new_priority, new_status)
                        st.success("Perubahan berhasil disimpan.")
                        st.rerun()

            st.markdown("#### Hapus tugas")
            st.warning("Penghapusan bersifat permanen dan tidak dapat dibatalkan.")
            confirm = st.checkbox(f"Saya yakin ingin menghapus tugas #{selected_id}")
            if st.button("🗑️ Hapus Tugas", disabled=not confirm):
                delete_task(user["id"], selected_id)
                st.success("Tugas berhasil dihapus.")
                st.rerun()