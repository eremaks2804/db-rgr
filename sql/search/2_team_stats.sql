-- Пошук 2. Статистика команд (GROUP BY + HAVING, 4 таблиці).
-- Параметри: city_pattern (рядок, LIKE), international (логічний True/False),
--            date_from/date_to (діапазон дат змагань), min_count (мін. кількість участей), lim.
SELECT k."назва",
       k."місто",
       count(*)                          AS "участей",
       count(DISTINCT s."id спортсмена") AS "спортсменів",
       round(avg(u."результат"), 2)      AS "сер. результат",
       min(u."місце")                    AS "найкраще місце"
FROM "Команда" k
JOIN "Спортсмен" s ON s."id команди"    = k."id команди"
JOIN "Участь"    u ON u."id спортсмена" = s."id спортсмена"
JOIN "Змагання"  z ON z."id змагання"   = u."id змагання"
WHERE k."місто" LIKE %(city_pattern)s
  AND z."міжнародне" = %(international)s
  AND z."дата" BETWEEN %(date_from)s AND %(date_to)s
GROUP BY k."id команди", k."назва", k."місто"
HAVING count(*) >= %(min_count)s
ORDER BY "сер. результат" DESC NULLS LAST
LIMIT %(lim)s;
