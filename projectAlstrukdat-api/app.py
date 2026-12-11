from datetime import date

import streamlit as st

from auth import init_session, show_auth
from database import init_db, load_tasks
from views.add_task import render_add_task
from views.dashboard import render_dashboard
from views.manage_tasks import render_manage_tasks
from views.schedule import render_schedule  

st.set_page_config(page_title="StudyBuddy", layout="wide")

init_db()
init_session()

if st.session_state.user is None:
    show_auth()
    st.stop()

# APK UTAMANYA LO KOK GITU???
user = st.session_state.user
today = date.today()

with st.sidebar:
    st.markdown('<div class="brand">StudyBuddy</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">Jadwal Beres, Hidup lebih lega</div>', unsafe_allow_html=True)
    st.markdown(f"**Halo, {user['full_name']}!**")
    page = st.radio("NAVIGASI", ["Dashboard", "Tambah Tugas", "Kelola Tugas", "Jadwal & Rekomendasi"])  
    st.markdown("---")
    if st.button("Keluar / Logout", use_container_width=True):
        st.session_state.user = None
        st.rerun()

tasks = load_tasks(user["id"])

if page == "Dashboard":
    render_dashboard(user, tasks, today)
elif page == "Tambah Tugas":
    render_add_task(user, today)
elif page == "Kelola Tugas":
    render_manage_tasks(user, tasks)
elif page == "Jadwal & Rekomendasi":  
    render_schedule(user, tasks, today)
