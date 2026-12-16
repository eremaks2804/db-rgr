"""Підключення до PostgreSQL і виконання параметризованих запитів (Psycopg 3)."""
import time
from pathlib import Path

import psycopg

from app.config import SQL_DIR, load_db_settings
from app.model.errors import AppError, translate


class Database:
    def __init__(self):
        self.conn: psycopg.Connection | None = None

    def connect(self) -> None:
        try:
            # autocommit=True: кожна окрема команда — своя транзакція;
            # для кількох команд поспіль використовується conn.transaction().
            self.conn = psycopg.connect(**load_db_settings(), autocommit=True)
        except psycopg.Error as exc:
            raise translate(exc) from None

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()

    def execute(self, query, params=None, operation: str = ""):
        """Виконує запит. Значення передаються ЛИШЕ через params (драйвер підставляє їх сам).

        Повертає (назви колонок, рядки, кількість змінених рядків, час у мс).
        """
        if self.conn is None:
            raise AppError("Немає з'єднання з базою даних.")
        try:
            with self.conn.cursor() as cur:
                start = time.perf_counter()
                cur.execute(query, params)
                rows = cur.fetchall() if cur.description else []
                elapsed_ms = (time.perf_counter() - start) * 1000
                columns = [d.name for d in cur.description] if cur.description else []
                return columns, rows, cur.rowcount, elapsed_ms
        except psycopg.Error as exc:
            raise translate(exc, operation) from None

    def transaction(self):
        """Блок команд в одній транзакції: або всі виконуються, або жодна (ROLLBACK)."""
        if self.conn is None:
            raise AppError("Немає з'єднання з базою даних.")
        return self.conn.transaction()

    @staticmethod
    def load_sql(relative_path: str) -> str:
        """Читає SQL-запит із теки sql/ (запити зберігаються окремо від коду)."""
        return (SQL_DIR / Path(relative_path)).read_text(encoding="utf-8")
