"""Сценарій 4: видалення спортсмена разом з його участями (ON DELETE CASCADE)."""
from _runner import query_one, run

(ath,) = query_one('SELECT "id спортсмена"::text FROM "Участь" '
                   'GROUP BY "id спортсмена" ORDER BY count(*) DESC LIMIT 1')
run([
    "1", "2",                    # Робота з таблицями -> Спортсмен
    "4", ath[:8], "так",         # Видалити запис
    "0", "0", "0",
])
