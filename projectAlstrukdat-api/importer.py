"""Impor jadwal kuliah dari file CSV atau Excel (.xlsx)."""
import io
import re
from datetime import datetime, time

import pandas as pd

from config import DAYS

MAX_ROWS = 500
MAX_BYTES = 2 * 1024 * 1024  # 

TEMPLATE_CSV = (
    "mata_kuliah,hari,jam_mulai,jam_selesai,ruang\n"
    "Algoritma dan Struktur Data,Senin,08:00,10:30,Lab 2\n"
    "Basis Data,Rabu,13:00,15:30,R. 3.1\n"
)

HEADER_ALIASES = {
    "course": {"mata_kuliah", "matakuliah", "matkul", "mk", "course", "nama_mata_kuliah"},
    "day": {"hari", "day"},
    "start_time": {"jam_mulai", "mulai", "jam_awal", "start", "start_time"},
    "end_time": {"jam_selesai", "selesai", "jam_akhir", "end", "end_time"},
    "room": {"ruang", "ruangan", "room", "kelas"},
}
REQUIRED = ["course", "day", "start_time", "end_time"]
DAY_ALIASES = {
    "senin": "Senin", "monday": "Senin", "selasa": "Selasa", "tuesday": "Selasa",
    "rabu": "Rabu", "wednesday": "Rabu", "kamis": "Kamis", "thursday": "Kamis",
    "jumat": "Jumat", "jum'at": "Jumat", "friday": "Jumat", "sabtu": "Sabtu", "saturday": "Sabtu",
    "minggu": "Minggu", "ahad": "Minggu", "sunday": "Minggu",
}


def _norm_header(value):
    return re.sub(r"[\s\-.]+", "_", str(value).strip().lower())


def parse_time(value):
    """Kembalikan 'HH:MM' dari teks (8:00, 08.00, 08:00:00), objek waktu Excel, atau pecahan hari Excel."""
    if value is None or (isinstance(value, float) and value != value):
        return None
    if isinstance(value, (datetime, pd.Timestamp)):
        return f"{value.hour:02d}:{value.minute:02d}"
    if isinstance(value, time):
        return f"{value.hour:02d}:{value.minute:02d}"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if 0 <= value < 1:  # Excel menyimpan jam sebagai pecahan hari
            minutes = round(value * 24 * 60)
            return f"{minutes // 60:02d}:{minutes % 60:02d}"
        return None
    match = re.fullmatch(r"\s*(\d{1,2})[:.](\d{2})(?:[:.]\d{2})?\s*", str(value))
    if not match:
        return None
    hour, minute = int(match.group(1)), int(match.group(2))
    if hour > 23 or minute > 59:
        return None
    return f"{hour:02d}:{minute:02d}"


def _clean_text(value):
    if value is None or (isinstance(value, float) and value != value):
        return ""
    return str(value).strip()


def parse_schedule_file(filename, file_bytes):
    """Baca dan validasi file jadwal. Mengembalikan (baris_valid, daftar_error)."""
    name = (filename or "").lower()
    if len(file_bytes) > MAX_BYTES:
        return [], ["Ukuran file maksimal 2 MB."]
    try:
        if name.endswith(".csv"):
            try:
                text = file_bytes.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = file_bytes.decode("latin-1")
            if not text.strip():
                return [], ["File kosong."]
            try:
                df = pd.read_csv(io.StringIO(text), sep=None, engine="python", dtype=str)  #
            except Exception:
                df = pd.read_csv(io.StringIO(text), sep=",", dtype=str)
        elif name.endswith(".xlsx"):
            df = pd.read_excel(io.BytesIO(file_bytes), dtype=object)
        else:
            return [], ["Format file harus .csv atau .xlsx."]
    except Exception as error:  
        return [], [f"File tidak dapat dibaca: {error}"]

    if df.empty:
        return [], ["File tidak berisi baris data."]
    if len(df) > MAX_ROWS:
        return [], [f"Maksimal {MAX_ROWS} baris per file (file ini {len(df)} baris)."]

    column_map = {}
    for column in df.columns:
        header = _norm_header(column)
        for field, aliases in HEADER_ALIASES.items():
            if header in aliases and field not in column_map:
                column_map[field] = column
    missing = [f for f in REQUIRED if f not in column_map]
    if missing:
        labels = {"course": "mata_kuliah", "day": "hari", "start_time": "jam_mulai", "end_time": "jam_selesai"}
        return [], ["Kolom wajib tidak ditemukan: " + ", ".join(labels[m] for m in missing)
                    + ". Gunakan header: mata_kuliah, hari, jam_mulai, jam_selesai, ruang (opsional)."]

    rows, errors = [], []
    for index, record in df.iterrows():
        line = index + 2  # baris 1 = header
        course = _clean_text(record[column_map["course"]])
        day = DAY_ALIASES.get(_clean_text(record[column_map["day"]]).lower())
        start = parse_time(record[column_map["start_time"]])
        end = parse_time(record[column_map["end_time"]])
        room = _clean_text(record[column_map["room"]]) if "room" in column_map else ""

        problems = []
        if not course:
            problems.append("mata kuliah kosong")
        elif len(course) > 60:
            problems.append("mata kuliah maksimal 60 karakter")
        if day is None:
            problems.append(f"hari tidak valid ({', '.join(DAYS)})")
        if start is None:
            problems.append("jam mulai tidak valid (contoh 08:00)")
        if end is None:
            problems.append("jam selesai tidak valid (contoh 10:30)")
        if start and end and start >= end:
            problems.append("jam selesai harus setelah jam mulai")
        if len(room) > 30:
            problems.append("ruang maksimal 30 karakter")
        if problems:
            errors.append(f"Baris {line}: " + "; ".join(problems) + ".")
            continue
        rows.append({"course": course, "day": day, "start_time": start, "end_time": end, "room": room})
    return rows, errors
