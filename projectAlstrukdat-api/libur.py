"""Hari libur nasional dari Nager.Date API (https://date.nager.at), disimpan sebagai cache di SQLite."""
import requests

from config import DEFAULT_COUNTRY, NAGER_URL
from database import replace_holidays


def fetch_holidays(year, country=DEFAULT_COUNTRY, timeout=10):
    """Ambil daftar libur dari API. Mengembalikan list dict: date, local_name, name."""
    response = requests.get(NAGER_URL.format(year=int(year), country=country), timeout=timeout)
    response.raise_for_status()
    if response.status_code == 204 or not response.content:
        return []
    return [
        {"date": item["date"], "local_name": item.get("localName") or item["name"], "name": item["name"]}
        for item in response.json()
    ]


def sync_holidays(year, country=DEFAULT_COUNTRY, timeout=10):
    """Ambil dari API lalu simpan ke database. Mengembalikan (berhasil, pesan)."""
    try:
        items = fetch_holidays(year, country, timeout)
    except (requests.RequestException, ValueError, KeyError) as error:
        return False, f"Gagal mengambil hari libur {year} dari Nager.Date: {error}"
    if not items:
        return False, f"API tidak mengembalikan data libur untuk tahun {year}."
    replace_holidays(year, country, items)
    return True, f"{len(items)} hari libur tahun {year} berhasil diambil dari Nager.Date."
