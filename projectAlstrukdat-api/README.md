# StudyBuddy — Gabungan Login + Manajemen Tugas

## Fitur
- Register dan login (username/email + password)
- Password disimpan sebagai hash PBKDF2, bukan teks biasa
- Setiap akun hanya melihat tugas miliknya sendiri
- Dashboard statistik dan grafik
- Tambah, cari, edit, ubah status, dan hapus tugas
- Database SQLite
- Jadwal kuliah: input manual atau impor file CSV/Excel
- Hari libur nasional otomatis dari Nager.Date API
- Skor prioritas tugas, waktu kosong per hari, dan jadwal belajar mingguan
- Rekomendasi belajar mingguan dari Google Gemini API (opsional, perlu API key)

## Struktur File
| File | Isi |
|------|-----|
| `app.py` | Titik masuk: konfigurasi halaman, gerbang login, sidebar, pemilihan halaman |
| `config.py` | `APP_DIR` dan `DB_PATH` |
| `security.py` | `hash_password`, `verify_password` |
| `database.py` | Koneksi, `init_db`, register/login, CRUD tugas |
| `auth.py` | Sesi login dan tampilan Login/Register |
| `views/dashboard.py` | Halaman Dashboard |
| `views/add_task.py` | Halaman Tambah Tugas |
| `views/manage_tasks.py` | Halaman Kelola Tugas |
| `views/schedule.py` | Halaman Jadwal & Rekomendasi (jadwal kuliah, hari libur, prioritas, AI) |
| `scheduler.py` | Algoritma: skor prioritas (heap), waktu kosong (gabung interval), jadwal belajar |
| `importer.py` | Baca dan validasi file jadwal CSV/Excel |
| `libur.py` | Ambil hari libur dari Nager.Date lalu simpan ke database |
| `ai.py` | Ringkasan terstruktur dan pemanggilan Gemini API |
| `contoh_jadwal_kuliah.csv` | Contoh file untuk impor jadwal |

## Menjalankan di Mac
```bash
cd ~/Documents/projectAlstrukdat
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

## Mengatur API Key Gemini (opsional)
Tanpa API key, semua fitur tetap jalan; hanya tab Rekomendasi AI yang menampilkan rekomendasi dari algoritma.
Buat key gratis di Google AI Studio (ai.google.dev), lalu pilih salah satu cara:

- Mac/Linux (sementara, per terminal): `export GEMINI_API_KEY="isi-key-kamu"`
- Atau buat file `.streamlit/secrets.toml` berisi: `GEMINI_API_KEY = "isi-key-kamu"`

Jangan pernah meng-commit key ke GitHub. File `.gitignore` sudah mengecualikan `.env` dan `.streamlit/secrets.toml`.
Nama model dapat diganti di halaman Rekomendasi AI atau lewat environment variable `GEMINI_MODEL`.

## Format File Jadwal Kuliah
Header: `mata_kuliah, hari, jam_mulai, jam_selesai, ruang` (ruang opsional). Hari: Senin sampai Minggu.
Jam ditulis `08:00`. Format .csv (pemisah koma atau titik koma) atau .xlsx, maksimal 500 baris.

## Menjalankan di Windows
Buka terminal pada folder yang berisi `app.py`, lalu jalankan:

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

Jika perintah `py` tidak tersedia tetapi `python` tersedia, ganti `py` dengan `python`.

## Database
File `studybuddy.db` dibuat otomatis di folder yang sama dengan `app.py`.

Jika kamu memiliki database dari versi sebelumnya:
1. Tutup aplikasi Streamlit.
2. Salin `studybuddy.db` lama ke folder ini, sejajar dengan `app.py`.
3. Jalankan aplikasi.
4. Daftar akun pertama akan menerima tugas lama yang sebelumnya belum memiliki pemilik akun.
5. Daftar akun berikutnya memiliki ruang tugas sendiri.

Simpan file database tersebut agar data tidak hilang. Jangan bagikan file database karena berisi data akun dan tugas.
