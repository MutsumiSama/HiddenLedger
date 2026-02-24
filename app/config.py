from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_DIR = DATA_DIR / "db"
EXPORTS_DIR = DATA_DIR / "exports"
BACKUPS_DIR = DATA_DIR / "backups"


def ensure_runtime_dirs() -> None:
    for path in (DATA_DIR, DB_DIR, EXPORTS_DIR, BACKUPS_DIR):
        path.mkdir(parents=True, exist_ok=True)


def get_db_path() -> Path:
    default_path = DB_DIR / "ledger.sqlite3"
    return Path(os.getenv("LEDGER_DB_PATH", default_path))


