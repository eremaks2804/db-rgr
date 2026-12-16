"""Параметризовані пошукові запити над кількома таблицями.

SQL зберігається у файлах sql/search/*.sql з іменованими параметрами %(ім'я)s;
значення фільтрів передаються словником у cursor.execute() — драйвер Psycopg
надсилає їх серверу окремо від тексту запиту.
"""
from dataclasses import dataclass

from app.model.database import Database


@dataclass(frozen=True)
class Param:
    name: str
    prompt: str
    type: str          # text_pattern | date | int | decimal | bool
    default: object


@dataclass(frozen=True)
class SearchQuery:
    title: str
    sql_file: str
    params: tuple[Param, ...]


QUERIES = (
    SearchQuery(
        "Результати спортсменів (ПІБ за шаблоном, період, діапазон місць)",
        "search/1_athlete_results.sql",
        (
            Param("name_pattern", "Шаблон ПІБ (LIKE, % — будь-які символи)", "text_pattern", "%"),
            Param("date_from", "Дата змагання від (РРРР-ММ-ДД)", "date", "2015-01-01"),
            Param("date_to", "Дата змагання до (РРРР-ММ-ДД)", "date", "2026-12-31"),
            Param("place_from", "Місце від", "int", 1),
            Param("place_to", "Місце до", "int", 3),
        ),
    ),
    SearchQuery(
        "Статистика команд (місто за шаблоном, міжнародні так/ні, період, мін. участей) — GROUP BY/HAVING",
        "search/2_team_stats.sql",
        (
            Param("city_pattern", "Шаблон міста (LIKE)", "text_pattern", "%"),
            Param("international", "Лише міжнародні змагання? (так/ні)", "bool", True),
            Param("date_from", "Дата змагань від (РРРР-ММ-ДД)", "date", "2015-01-01"),
            Param("date_to", "Дата змагань до (РРРР-ММ-ДД)", "date", "2026-12-31"),
            Param("min_count", "Мінімальна кількість участей команди", "int", 1),
        ),
    ),
    SearchQuery(
        "Змагання за учасниками (назва за шаблоном, роки народження, діапазон результатів) — GROUP BY",
        "search/3_competition_stats.sql",
        (
            Param("title_pattern", "Шаблон назви змагання (LIKE)", "text_pattern", "%"),
            Param("birth_from", "Дата народження від (РРРР-ММ-ДД)", "date", "1985-01-01"),
            Param("birth_to", "Дата народження до (РРРР-ММ-ДД)", "date", "2010-12-31"),
            Param("res_from", "Результат від", "decimal", 0),
            Param("res_to", "Результат до", "decimal", 999999),
        ),
    ),
)


class SearchService:
    def __init__(self, db: Database):
        self.db = db

    def run(self, query: SearchQuery, values: dict, limit: int):
        """Виконує пошук. Повертає (колонки, рядки, час виконання в мс)."""
        params = dict(values, lim=limit)
        columns, rows, _, ms = self.db.execute(self.db.load_sql(query.sql_file), params)
        return columns, rows, ms
