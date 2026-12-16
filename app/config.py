"""Налаштування підключення до PostgreSQL.

Значення читаються зі змінних оточення, а якщо їх немає — з файлу .env у корені проєкту.
Файл .env не потрапляє в репозиторій (див. .gitignore); зразок — .env.example.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
LOG_FILE = ROOT / "errors.log"

_DEFAULTS = {
    "DB_HOST": "localhost",
    "DB_PORT": "5432",
    "DB_NAME": "postgres",
    "DB_USER": "postgres",
    "DB_PASSWORD": "",
}


def _read_env_file(path: Path) -> dict:
    values = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_db_settings() -> dict:
    """Повертає параметри для psycopg.connect()."""
    file_values = _read_env_file(ROOT / ".env")
    get = lambda key: os.environ.get(key) or file_values.get(key) or _DEFAULTS[key]
    return {
        "host": get("DB_HOST"),
        "port": int(get("DB_PORT")),
        "dbname": get("DB_NAME"),
        "user": get("DB_USER"),
        "password": get("DB_PASSWORD"),
    }
