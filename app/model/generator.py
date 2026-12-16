"""Пакетна генерація псевдовипадкових даних засобами SQL (generate_series, random, md5, масиви).

Python лише передає кількість рядків параметром; самі дані створює PostgreSQL
запитами з теки sql/generate/.
"""
from app.model.database import Database

# таблиця -> файл SQL; порядок важливий через зовнішні ключі
GENERATORS = {
    "Команда": "generate/teams.sql",
    "Спортсмен": "generate/athletes.sql",
    "Змагання": "generate/competitions.sql",
    "Участь": "generate/participations.sql",
}

MAX_ATTEMPTS = 5


class DataGenerator:
    def __init__(self, db: Database):
        self.db = db

    def generate(self, table_name: str, count: int):
        """Генерує count рядків. Повертає (скільки вставлено, час у мс).

        Рідкісні дублікати UNIQUE/PK пропускаються через ON CONFLICT DO NOTHING,
        тому генерація повторюється для решти рядків (до MAX_ATTEMPTS разів).
        Якщо батьківська таблиця порожня, буде вставлено 0 рядків.
        """
        query = self.db.load_sql(GENERATORS[table_name])
        inserted, total_ms = 0, 0.0
        for _ in range(MAX_ATTEMPTS):
            remaining = count - inserted
            if remaining <= 0:
                break
            _, _, rowcount, ms = self.db.execute(query, {"count": remaining}, operation="insert")
            total_ms += ms
            if rowcount <= 0:
                break
            inserted += rowcount
        return inserted, total_ms
