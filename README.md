# StudyBuddy — Gabungan Login + Manajemen Tugas

## Fitur
- Register dan login (username/email + password)
- Password disimpan sebagai hash PBKDF2, bukan teks biasa
- Setiap akun hanya melihat tugas miliknya sendiri
- Dashboard statistik dan grafik
- Tambah, cari, edit, ubah status, dan hapus tugas
- Database SQLite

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
