import hashlib
import json
from datetime import time, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

import ai
from config import DAYS, DEFAULT_COUNTRY
from database import add_classes, delete_class, load_classes, load_holidays
from importer import TEMPLATE_CSV, parse_schedule_file
from libur import sync_holidays
from scheduler import build_plan, daily_capacity, find_conflicts, rank_tasks, workload_warnings


def _hhmm(value):
    return f"{value.hour:02d}:{value.minute:02d}"


def _years_needed(today, horizon):
    return sorted({today.year, (today + timedelta(days=horizon)).year})


def _ensure_holidays(years):
    """Coba ambil libur dari API sekali per sesi untuk tahun yang belum ada di database."""
    tried = st.session_state.setdefault("libur_tried", set())
    for year in years:
        if year in tried:
            continue
        tried.add(year)
        if load_holidays(year, DEFAULT_COUNTRY).empty:
            ok, message = sync_holidays(year, DEFAULT_COUNTRY, timeout=5)
            if not ok:
                st.session_state["libur_error"] = message


def _holiday_map(years):
    result = {}
    for year in years:
        df = load_holidays(year, DEFAULT_COUNTRY)
        for row in df.itertuples():
            result[row.date] = row.local_name
    return result


# -------------------- BAGIAN JADWAL & REKOMENDASI --------------------
def render_schedule(user, tasks, today):
    st.markdown('<div class="hero"><h1>Jadwal & Rekomendasi </h1><p>Atur jadwal kuliah, cek hari libur, lihat prioritas tugas, dan dapatkan rekomendasi belajar mingguan.</p></div>', unsafe_allow_html=True)

    with st.expander("Pengaturan perencanaan", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            horizon = st.slider("Rentang (hari)", 3, 14, 7)
        with c2:
            max_study = st.slider("Jam belajar maks / hari", 1.0, 8.0, 4.0, step=0.5)
        with c3:
            window_start = st.time_input("Hari dimulai", value=time(8, 0))
        with c4:
            window_end = st.time_input("Hari berakhir", value=time(21, 0))
        study_on_holidays = st.checkbox("Boleh belajar di hari libur nasional", value=False)
    if window_end <= window_start:
        st.error("Jam berakhir harus setelah jam mulai pada Pengaturan perencanaan.")
        return

    years = _years_needed(today, horizon)
    _ensure_holidays(years)

    classes_df = load_classes(user["id"])
    classes = classes_df.to_dict("records")
    holidays = _holiday_map(years)
    conflicts = find_conflicts(classes)

    ranked = rank_tasks(tasks, today)
    capacity = daily_capacity(today, horizon, classes, holidays, _hhmm(window_start), _hhmm(window_end),
                              max_study, study_on_holidays)
    plan, unscheduled = build_plan(ranked, capacity, today)
    warnings = workload_warnings(capacity, plan, unscheduled, ranked, today)

    tab_kuliah, tab_libur, tab_plan, tab_ai = st.tabs(
        ["Jadwal Kuliah", "Hari Libur", "Prioritas & Jadwal Belajar", "Rekomendasi AI"])

    # ---------- Jadwal kuliah ----------
    with tab_kuliah:
        st.markdown('<div class="section-title">Tambah Manual</div>', unsafe_allow_html=True)
        with st.form("add_class_form", clear_on_submit=True):
            k1, k2 = st.columns(2)
            with k1:
                course = st.text_input("Mata kuliah *", max_chars=60)
                day = st.selectbox("Hari *", DAYS)
            with k2:
                room = st.text_input("Ruang", max_chars=30)
                t1, t2 = st.columns(2)
                with t1:
                    start = st.time_input("Jam mulai *", value=time(8, 0), key="cls_start")
                with t2:
                    end = st.time_input("Jam selesai *", value=time(10, 0), key="cls_end")
            if st.form_submit_button("Simpan Jadwal", use_container_width=True):
                if not course.strip():
                    st.error("Mata kuliah wajib diisi.")
                elif end <= start:
                    st.error("Jam selesai harus setelah jam mulai.")
                else:
                    inserted, skipped = add_classes(user["id"], [{
                        "course": course.strip(), "day": day, "start_time": _hhmm(start),
                        "end_time": _hhmm(end), "room": room.strip()}])
                    if inserted:
                        st.success("Jadwal kuliah disimpan.")
                        st.rerun()
                    else:
                        st.warning("Jadwal yang sama sudah ada.")

        st.markdown('<div class="section-title">Impor dari CSV / Excel</div>', unsafe_allow_html=True)
        st.caption("Kolom: mata_kuliah, hari, jam_mulai, jam_selesai, ruang (opsional). Format file .csv atau .xlsx, maksimal 500 baris.")
        st.download_button("Unduh contoh file CSV", data=TEMPLATE_CSV, file_name="contoh_jadwal_kuliah.csv", mime="text/csv")
        uploaded = st.file_uploader("Unggah jadwal kuliah", type=["csv", "xlsx"])
        if uploaded is not None:
            rows, errors = parse_schedule_file(uploaded.name, uploaded.getvalue())
            if errors:
                with st.expander(f"{len(errors)} masalah ditemukan", expanded=not rows):
                    for message in errors[:30]:
                        st.warning(message)
            if rows:
                st.dataframe(pd.DataFrame(rows).rename(columns={
                    "course": "Mata Kuliah", "day": "Hari", "start_time": "Mulai", "end_time": "Selesai", "room": "Ruang"}),
                    use_container_width=True, hide_index=True)
                if st.button(f"Simpan {len(rows)} baris ke jadwal", type="primary"):
                    inserted, skipped = add_classes(user["id"], rows)
                    st.success(f"{inserted} jadwal disimpan, {skipped} dilewati karena sudah ada.")
                    st.rerun()

        st.markdown('<div class="section-title">Jadwal Kuliah Saya</div>', unsafe_allow_html=True)
        if classes_df.empty:
            st.info("Belum ada jadwal kuliah.")
        else:
            for c in conflicts:
                st.warning(f'Jadwal bertabrakan pada {c["day"]}: {c["a"]} ({c["a_time"]}) dan {c["b"]} ({c["b_time"]}).')
            st.dataframe(classes_df.rename(columns={
                "id": "ID", "course": "Mata Kuliah", "day": "Hari", "start_time": "Mulai",
                "end_time": "Selesai", "room": "Ruang"}), use_container_width=True, hide_index=True)
            options = {f'#{int(r.id)} · {r.course} ({r.day} {r.start_time}-{r.end_time})': int(r.id) for r in classes_df.itertuples()}
            chosen = st.selectbox("Pilih jadwal untuk dihapus", list(options.keys()))
            if st.button("Hapus jadwal terpilih"):
                delete_class(user["id"], options[chosen])
                st.success("Jadwal dihapus.")
                st.rerun()

    # ---------- Hari libur ----------
    with tab_libur:
        st.markdown('<div class="section-title">Hari Libur Nasional Indonesia</div>', unsafe_allow_html=True)
        st.caption("Sumber data: Nager.Date (date.nager.at). Data disimpan di database sehingga tetap tersedia saat offline.")
        year = st.selectbox("Tahun", sorted({today.year, today.year + 1}))
        if st.button("Ambil / perbarui dari API"):
            ok, message = sync_holidays(year, DEFAULT_COUNTRY)
            (st.success if ok else st.error)(message)
            if ok:
                st.rerun()
        if st.session_state.get("libur_error"):
            st.warning(st.session_state["libur_error"] + " Aplikasi memakai data yang tersimpan di database jika ada.")
        libur_df = load_holidays(year, DEFAULT_COUNTRY)
        if libur_df.empty:
            st.info("Belum ada data libur untuk tahun ini. Klik tombol di atas (butuh koneksi internet).")
        else:
            libur_df["Hari"] = libur_df["date"].map(lambda d: DAYS[d.weekday()])
            st.caption(f"Terakhir diambil: {libur_df['fetched_at'].iloc[0]}")
            st.dataframe(libur_df.rename(columns={"date": "Tanggal", "local_name": "Nama Libur", "name": "Nama (Inggris)"})
                         [["Tanggal", "Hari", "Nama Libur", "Nama (Inggris)"]], use_container_width=True, hide_index=True)

    # ---------- Prioritas & jadwal belajar ----------
    with tab_plan:
        if not ranked:
            st.info("Belum ada tugas aktif. Tambahkan tugas lewat menu Tambah Tugas.")
        else:
            st.markdown('<div class="section-title">Urutan Prioritas Tugas</div>', unsafe_allow_html=True)
            st.dataframe(pd.DataFrame([{
                "Peringkat": t["rank"], "Tugas": t["title"], "Mata Kuliah": t["course"], "Deadline": t["deadline"],
                "Sisa hari": t["days_left"], "Estimasi (jam)": t["hours"], "Kepentingan": t["importance"], "Skor": t["score"],
            } for t in ranked]), use_container_width=True, hide_index=True)
            with st.expander("Cara menghitung skor prioritas"):
                st.markdown(
                    "`skor = 100 × (0,5 × urgensi + 0,3 × kepentingan + 0,2 × durasi)`\n\n"
                    "- **Urgensi** = 1 − sisa_hari / 14, dibatasi 0 sampai 1 (terlambat atau hari ini = 1)\n"
                    "- **Kepentingan** = tingkat kepentingan / 5 (tugas lama memakai prioritas: Tinggi 5, Sedang 3, Rendah 1)\n"
                    "- **Durasi** = min(estimasi jam, 8) / 8 (tugas lama dianggap 2 jam)\n\n"
                    "Tugas diurutkan memakai *max-heap* (`heapq`), lalu dibagikan ke hari-hari yang punya waktu kosong.")

        st.markdown('<div class="section-title">Waktu Kosong per Hari</div>', unsafe_allow_html=True)
        used = {}
        for p in plan:
            used[p["date"]] = round(used.get(p["date"], 0) + p["hours"], 2)
        cap_df = pd.DataFrame([{
            "Tanggal": d["date"].strftime("%d/%m"), "Hari": d["day_name"], "Libur": d["holiday"] or "-",
            "Jam kuliah": d["class_hours"], "Waktu kosong (jam)": d["free_hours"],
            "Kapasitas belajar (jam)": d["capacity_hours"], "Terjadwal (jam)": used.get(d["date"], 0.0),
        } for d in capacity])
        st.dataframe(cap_df, use_container_width=True, hide_index=True)
        chart_df = cap_df.assign(Label=cap_df["Hari"] + " " + cap_df["Tanggal"]).melt(
            id_vars="Label", value_vars=["Kapasitas belajar (jam)", "Terjadwal (jam)"], var_name="Jenis", value_name="Jam")
        fig = px.bar(chart_df, x="Label", y="Jam", color="Jenis", barmode="group")
        fig.update_layout(height=300, xaxis_title="", legend_title_text="", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

        if ranked:
            st.markdown('<div class="section-title">Jadwal Belajar (dari algoritma)</div>', unsafe_allow_html=True)
            if plan:
                st.dataframe(pd.DataFrame([{
                    "Tanggal": p["date"].strftime("%d/%m/%Y"), "Hari": p["day_name"], "Tugas": p["title"],
                    "Mata Kuliah": p["course"], "Jam": p["hours"]} for p in plan]), use_container_width=True, hide_index=True)
            else:
                st.info("Tidak ada waktu kosong pada rentang ini untuk menjadwalkan tugas.")
            for message in warnings:
                st.warning(message)
            if not warnings and plan:
                st.success("Beban kegiatan dalam rentang ini masih aman.")

    # ---------- Rekomendasi AI ----------
    with tab_ai:
        st.markdown('<div class="section-title">Rekomendasi Belajar dengan Gemini</div>', unsafe_allow_html=True)
        try:
            secret_key = st.secrets.get("GEMINI_API_KEY")
        except Exception:  # tidak ada file secrets.toml
            secret_key = None
        api_key = ai.resolve_api_key(secret_key)

        model = st.text_input("Model Gemini", value=ai.default_model(),
                              help="Nama model bisa berubah dari waktu ke waktu. Cek daftar terbaru di ai.google.dev.")
        st.caption("Data yang dikirim ke Gemini: judul tugas, mata kuliah, deadline, skor, waktu kosong, dan hari libur. "
                   "Nama, email, dan deskripsi tugas tidak dikirim.")
        summary = ai.build_summary(ranked, capacity, plan, unscheduled, holidays, conflicts, today)

        if not api_key:
            st.info("API key belum diatur, jadi rekomendasi AI belum bisa dibuat. Atur `GEMINI_API_KEY` "
                    "(lihat README), lalu jalankan ulang aplikasi. Sementara itu, ini rekomendasi dari algoritma:")
            st.markdown(ai.fallback_text(plan, warnings))
        elif not ranked:
            st.info("Belum ada tugas aktif untuk dianalisis.")
        else:
            cache_key = hashlib.sha256((model + json.dumps(summary, sort_keys=True, default=str)).encode()).hexdigest()[:16]
            if st.button("Buat rekomendasi dengan Gemini", type="primary"):
                with st.spinner("Menghubungi Gemini API..."):
                    text, error = ai.generate_recommendation(summary, api_key, model)
                st.session_state["ai_result"] = {"key": cache_key, "text": text, "error": error}
            result = st.session_state.get("ai_result")
            if result and result["key"] == cache_key:
                if result["error"]:
                    st.error(result["error"])
                    st.markdown("**Rekomendasi dari algoritma (tanpa AI):**")
                    st.markdown(ai.fallback_text(plan, warnings))
                else:
                    st.markdown(result["text"])
                    st.caption("Dihasilkan oleh Gemini. Periksa kembali sebelum dipakai; AI bisa keliru.")
