import plotly.express as px
import streamlit as st


# -------------------- BAGIAN DASHBOARD --------------------
def render_dashboard(user, tasks, today):
    st.markdown(f'<div class="hero"><h1>Halo, {user["full_name"]}! </h1><p>Jadwal Beres, Hidup lebih lega.</p></div>', unsafe_allow_html=True)
    total = len(tasks)
    completed = int((tasks["status"] == "Selesai").sum()) if total else 0
    pending = total - completed
    overdue = int(((tasks["deadline"] < today) & (tasks["status"] != "Selesai")).sum()) if total else 0

    cols = st.columns(4)
    metrics = [
        ("Total Tugas", total, "Semua tugas tercatat"),
        ("Selesai", completed, "Tugas sudah diselesaikan"),
        ("Belum Selesai", pending, "Tugas yang masih berjalan"),
        ("Terlambat", overdue, "Melewati deadline"),
    ]
    for col, (label, value, note) in zip(cols, metrics):
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    left, right = st.columns([1.1, 1])
    with left:
        st.markdown('<div class="section-title">Tugas Terdekat</div>', unsafe_allow_html=True)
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
        st.markdown('<div class="section-title">Status Tugas</div>', unsafe_allow_html=True)
        if tasks.empty:
            st.info("Grafik muncul setelah ada tugas.")
        else:
            counts = tasks["status"].value_counts().rename_axis("Status").reset_index(name="Jumlah")
            fig = px.pie(counts, names="Status", values="Jumlah", hole=.62,
                         color_discrete_sequence=["#FFC0CB", "#22C55E", "#FFFF00"])
            fig.update_layout(margin=dict(t=8,b=8,l=8,r=8), paper_bgcolor="rgba(0,0,0,0)", height=260, legend_title_text="")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown('<div class="section-title">Tugas berdasarkan Prioritas</div>', unsafe_allow_html=True)
    if not tasks.empty:
        order = ["Tinggi", "Sedang", "Rendah"]
        counts = tasks["priority"].value_counts().reindex(order, fill_value=0).rename_axis("Prioritas").reset_index(name="Jumlah")
        fig = px.bar(counts, x="Prioritas", y="Jumlah", text="Jumlah", color="Prioritas",
                     color_discrete_map={"Tinggi":"#F97316","Sedang":"#FF0000","Rendah":"#0000FF"})
        fig.update_layout(showlegend=False, height=270, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", yaxis_title="Jumlah Tugas", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

