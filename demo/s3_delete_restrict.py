"""Сценарій 3: видалення команди, у якої є спортсмени (ON DELETE NO ACTION)."""
from _runner import query_one, run

(team,) = query_one('SELECT "id команди"::text FROM "Спортсмен" '
                    'GROUP BY "id команди" ORDER BY count(*) DESC LIMIT 1')
run([
    "1", "1",                    # Робота з таблицями -> Команда
    "4", team[:8], "так",        # Видалити запис
    "0", "0", "0",
])
