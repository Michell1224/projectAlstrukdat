"""Algoritma perencanaan: skor prioritas, waktu kosong, dan jadwal belajar.

Murni Python (tanpa Streamlit/database) supaya mudah diuji dan dijelaskan di laporan.
"""
import heapq
from datetime import timedelta

from config import DAYS

# PRIORITASMU KI AKU ATAU DE'E 
PRIORITY_TO_IMPORTANCE = {"Tinggi": 5, "Sedang": 3, "Rendah": 1}
DEFAULT_HOURS = 2.0          
URGENCY_WINDOW_DAYS = 14      
MAX_HOURS_NORM = 8.0          
W_URGENCY, W_IMPORTANCE, W_DURATION = 0.5, 0.3, 0.2


def _num(value, default):
    """Ubah nilai database (bisa None/NaN) menjadi angka, atau default."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return default if number != number else number 


def task_importance(task):
    value = _num(task.get("importance"), None)
    if value is None:
        return PRIORITY_TO_IMPORTANCE.get(task.get("priority"), 3)
    return int(min(max(value, 1), 5))


def task_hours(task):
    return max(_num(task.get("estimated_hours"), DEFAULT_HOURS), 0.5)


def priority_score(deadline, importance, hours, today):
    """Skor 0-100. Makin besar = makin didahulukan.

    skor = 100 * (0.5 * urgensi + 0.3 * kepentingan + 0.2 * durasi)
      urgensi    = 1 - sisa_hari / 14, dibatasi 0..1 (terlambat/hari ini = 1)
      kepentingan = tingkat_kepentingan / 5
      durasi     = min(estimasi_jam, 8) / 8
    """
    days_left = (deadline - today).days
    urgency = min(max(1 - days_left / URGENCY_WINDOW_DAYS, 0.0), 1.0)
    score = W_URGENCY * urgency + W_IMPORTANCE * (importance / 5) + W_DURATION * (min(hours, MAX_HOURS_NORM) / MAX_HOURS_NORM)
    return round(100 * score, 1)


def rank_tasks(tasks_df, today):
    """Urutkan tugas yang belum selesai dengan max-heap (heapq): skor terbesar keluar dulu."""
    heap = []
    if tasks_df is not None and not tasks_df.empty:
        for row in tasks_df.to_dict("records"):
            if row.get("status") == "Selesai":
                continue
            importance, hours = task_importance(row), task_hours(row)
            score = priority_score(row["deadline"], importance, hours, today)
            item = {
                "id": int(row["id"]), "title": row["title"], "course": row["course"],
                "deadline": row["deadline"], "priority": row["priority"], "status": row["status"],
                "importance": importance, "hours": hours, "score": score,
                "days_left": (row["deadline"] - today).days,
            }
           
            heapq.heappush(heap, (-score, row["deadline"].toordinal(), item["id"], item))
    ordered = []
    while heap:
        ordered.append(heapq.heappop(heap)[3])
    for rank, item in enumerate(ordered, start=1):
        item["rank"] = rank
    return ordered


# waktunya kosong tapi kok ga bales yaa?
def to_minutes(hhmm):
    hours, minutes = str(hhmm).split(":")[:2]
    return int(hours) * 60 + int(minutes)


def merge_intervals(intervals):
    """Gabungkan interval (mulai, selesai) yang tumpang tindih atau bersambung."""
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(s, e) for s, e in merged]


def free_minutes(window_start, window_end, busy):
    """Menit kosong dalam jendela [window_start, window_end] setelah dikurangi interval sibuk."""
    clipped = [(max(s, window_start), min(e, window_end)) for s, e in busy if e > window_start and s < window_end]
    busy_total = sum(e - s for s, e in merge_intervals(clipped))
    return max((window_end - window_start) - busy_total, 0)


def find_conflicts(classes):
    """Pasangan kelas pada hari yang sama yang jamnya bertabrakan."""
    conflicts = []
    by_day = {}
    for c in classes:
        by_day.setdefault(c["day"], []).append(c)
    for day in DAYS:
        items = sorted(by_day.get(day, []), key=lambda c: to_minutes(c["start_time"]))
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if to_minutes(b["start_time"]) < to_minutes(a["end_time"]):
                    conflicts.append({
                        "day": day, "a": a["course"], "b": b["course"],
                        "a_time": f'{a["start_time"]}-{a["end_time"]}', "b_time": f'{b["start_time"]}-{b["end_time"]}',
                    })
    return conflicts


def daily_capacity(start_date, days, classes, holidays, window_start="08:00", window_end="21:00",
                   max_study_hours=4.0, study_on_holidays=False):
    """Kapasitas belajar per hari.

    waktu_kosong = jendela_hari - jam_kuliah (interval digabung)
    kapasitas    = min(waktu_kosong, jam_belajar_maks)
    holidays: dict {date: nama_libur}. Hari libur: tidak ada kuliah dan kapasitas 0,
    kecuali study_on_holidays=True.
    """
    w_start, w_end = to_minutes(window_start), to_minutes(window_end)
    result = []
    for offset in range(days):
        day = start_date + timedelta(days=offset)
        day_name = DAYS[day.weekday()]
        holiday_name = holidays.get(day)
        busy = []
        if holiday_name is None:
            busy = [(to_minutes(c["start_time"]), to_minutes(c["end_time"])) for c in classes if c["day"] == day_name]
        class_minutes = sum(e - s for s, e in merge_intervals([(max(s, w_start), min(e, w_end)) for s, e in busy if e > w_start and s < w_end]))
        free = free_minutes(w_start, w_end, busy) / 60
        if holiday_name is not None and not study_on_holidays:
            capacity = 0.0
        else:
            capacity = min(free, max_study_hours)
        result.append({
            "date": day, "day_name": day_name, "holiday": holiday_name,
            "class_hours": round(class_minutes / 60, 2), "free_hours": round(free, 2),
            "capacity_hours": round(capacity, 2),
        })
    return result



def build_plan(ranked, capacity_days, today):
    """Bagikan jam belajar ke hari-hari secara greedy menurut urutan prioritas.

    - Tugas dengan deadline di dalam rentang: seluruh jam harus muat sebelum/pada deadline.
    - Tugas dengan deadline di luar rentang: hanya porsi proporsional minggu ini
      (jam * panjang_rentang / sisa_hari) yang dijadwalkan.
    - Tugas terlambat: boleh diisi di hari mana pun dalam rentang.
    Mengembalikan (plan, unscheduled).
    """
    horizon = len(capacity_days)
    remaining = {d["date"]: d["capacity_hours"] for d in capacity_days}
    last_date = capacity_days[-1]["date"] if capacity_days else today
    plan, unscheduled = [], []

    for task in ranked:
        deadline = task["deadline"]
        in_range = deadline <= last_date
        if in_range:
            need = task["hours"]
        else:
            span = max((deadline - today).days + 1, horizon)
            need = task["hours"] * horizon / span
        need = round(need, 2)
        overdue = deadline < today

        for d in capacity_days:
            if need <= 1e-9:
                break
            if not overdue and d["date"] > deadline:
                break
            available = remaining[d["date"]]
            if available <= 1e-9:
                continue
            take = round(min(available, need), 2)
            remaining[d["date"]] = round(available - take, 2)
            need = round(need - take, 2)
            plan.append({"date": d["date"], "day_name": d["day_name"], "task_id": task["id"],
                         "title": task["title"], "course": task["course"], "hours": take})
        if need > 1e-9:
            unscheduled.append({"task_id": task["id"], "title": task["title"], "course": task["course"],
                                "deadline": deadline, "hours_left": round(need, 2)})
    return plan, unscheduled


def workload_warnings(capacity_days, plan, unscheduled, ranked, today):
    """Peringatan beban kegiatan dalam bahasa Indonesia."""
    warnings = []
    overdue = [t for t in ranked if t["deadline"] < today]
    if overdue:
        warnings.append(f"{len(overdue)} tugas sudah melewati deadline: " + ", ".join(t["title"] for t in overdue[:5]) + ".")
    for item in unscheduled:
        warnings.append(f'Tugas "{item["title"]}" masih butuh {item["hours_left"]} jam lagi, tetapi waktu kosong sebelum deadline '
                        f'({item["deadline"]:%d/%m/%Y}) tidak cukup.')
    used = {}
    for p in plan:
        used[p["date"]] = used.get(p["date"], 0) + p["hours"]
    for d in capacity_days:
        capacity = d["capacity_hours"]
        if capacity > 0 and used.get(d["date"], 0) / capacity >= 0.9:
            warnings.append(f'Beban tinggi pada {d["day_name"]} {d["date"]:%d/%m}: {used[d["date"]]:g} dari {capacity:g} jam kapasitas terpakai.')
    return warnings
