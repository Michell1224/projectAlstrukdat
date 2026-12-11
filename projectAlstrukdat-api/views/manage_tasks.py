import streamlit as st

from database import delete_task, update_task


# -------------------- BAGIAN KELOLA TUGAS --------------------
def render_manage_tasks(user, tasks):
    st.markdown('<div class="hero"><h1>Kelola Tugas </h1><p>Edit informasi, ubah status, atau hapus tugas yang sudah tidak diperlukan.</p></div>', unsafe_allow_html=True)
    if tasks.empty:
        st.info("Belum ada tugas untuk dikelola. Tambahkan tugas terlebih dahulu.")
    else:
        search = st.text_input(" Cari tugas atau mata kuliah", placeholder="Ketik kata kunci...")
        filtered = tasks.copy()
        if search.strip():
            mask = filtered["title"].str.contains(search, case=False, na=False) | filtered["course"].str.contains(search, case=False, na=False)
            filtered = filtered[mask]

        st.dataframe(filtered[["id","title","course","deadline","priority","status"]].rename(columns={
            "id":"ID", "title":"Nama Tugas", "course":"Mata Kuliah", "deadline":"Deadline",
            "priority":"Prioritas", "status":"Status"}), use_container_width=True, hide_index=True)

        st.markdown('<div class="section-title"> Edit atau Hapus Tugas</div>', unsafe_allow_html=True)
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
                # [BARU] estimasi durasi dan kepentingan (tugas lama yang belum punya nilai memakai nilai bawaan)
                cur_hours, cur_importance = row.get("estimated_hours"), row.get("importance")
                cur_hours = 2.0 if cur_hours is None or cur_hours != cur_hours else min(max(float(cur_hours), 0.5), 40.0)
                cur_importance = 3 if cur_importance is None or cur_importance != cur_importance else min(max(int(cur_importance), 1), 5)
                c3, c4 = st.columns(2)
                with c3:
                    new_hours = st.number_input("Estimasi durasi pengerjaan (jam)", min_value=0.5, max_value=40.0, value=cur_hours, step=0.5)
                with c4:
                    new_importance = st.slider("Tingkat kepentingan (1-5)", 1, 5, cur_importance)
                save = st.form_submit_button("Simpan Perubahan", use_container_width=True)
                if save:
                    if not new_title.strip() or not new_course.strip():
                        st.error("Nama tugas dan mata kuliah tidak boleh kosong.")
                    else:
                        update_task(user["id"], selected_id, new_title, new_course, new_description,
                                    new_deadline, new_priority, new_status,
                                    estimated_hours=new_hours, importance=new_importance)  # [BARU]
                        st.success("Perubahan berhasil disimpan.")
                        st.rerun()

            st.markdown("#### Hapus tugas")
            st.warning("Penghapusan bersifat permanen dan tidak dapat dibatalkan.")
            confirm = st.checkbox(f"Saya yakin ingin menghapus tugas #{selected_id}")
            if st.button(" Hapus Tugas", disabled=not confirm):
                delete_task(user["id"], selected_id)
                st.success("Tugas berhasil dihapus.")
                st.rerun()
