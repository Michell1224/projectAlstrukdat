from pathlib import Path

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "studybuddy.db"

#ANJAY
DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

# Nager.Date (hari libur nasional) - tanpa API key
DEFAULT_COUNTRY = "ID"
NAGER_URL = "https://date.nager.at/api/v3/publicholidays/{year}/{country}"

#API BUAT HARI LIBUR COK
DEFAULT_GEMINI_MODEL = "gemini-flash-latest"
