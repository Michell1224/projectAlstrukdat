from datetime import timedelta

import streamlit as st

from database import add_task


# -------------------- BAGIAN TAMBAH TUGAS --------------------
def render_add_task(user, today):
    st.markdown('<div class="hero"><h1>Tambah Tugas Baru ✨</h1><p>Catat tugas kuliahmu supaya tidak ada deadline yang terlewat.</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Informasi Tugas</div>', unsafe_allow_html=True)
    with st.form("add_task_form", clear_on_submit=True):
        title = st.text_input("Nama tugas *", placeholder="Contoh: Membuat laporan praktikum")
        course = st.text_input("Mata kuliah *", placeholder="Contoh: Algoritma dan Struktur Data")
        description = st.text_area("Deskripsi (opsional)", height=90)
        c1, c2 = st.columns(2)
        with c1:
            deadline = st.date_input("Deadline *", value=today + timedelta(days=7), min_value=today, format="DD/MM/YYYY")
        with c2:
            priority = st.selectbox("Prioritas *", ["Tinggi", "Sedang", "Rendah"])
        # [BARU] data untuk skor prioritas dan jadwal belajar
        c3, c4 = st.columns(2)
        with c3:
            estimated_hours = st.number_input("Estimasi durasi pengerjaan (jam)", min_value=0.5, max_value=40.0, value=2.0, step=0.5)
        with c4:
            importance = st.slider("Tingkat kepentingan (1-5)", 1, 5, 3)
        submitted = st.form_submit_button("Simpan Tugas", use_container_width=True)
        if submitted:
            if not title.strip() or not course.strip():
                st.error("Nama tugas dan mata kuliah wajib diisi.")
            else:
                add_task(user["id"], title, course, description, deadline, priority,
                         estimated_hours=estimated_hours, importance=importance)  # [BARU]
                st.success(f"Tugas **{title}** berhasil disimpan!")
                st.rerun()
