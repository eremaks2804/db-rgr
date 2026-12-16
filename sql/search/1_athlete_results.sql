-- Пошук 1. Результати спортсменів (4 таблиці).
-- Параметри: name_pattern (рядок, шаблон ILIKE), date_from/date_to (діапазон дат змагання),
--            place_from/place_to (діапазон місць), lim (макс. рядків).
SELECT s."ПІБ",
       k."назва"     AS "команда",
       z."назва"     AS "змагання",
       z."дата",
       u."місце",
       u."результат"
FROM "Участь" u
JOIN "Спортсмен" s ON s."id спортсмена" = u."id спортсмена"
JOIN "Команда"   k ON k."id команди"    = s."id команди"
JOIN "Змагання"  z ON z."id змагання"   = u."id змагання"
WHERE s."ПІБ" ILIKE %(name_pattern)s
  AND z."дата"  BETWEEN %(date_from)s  AND %(date_to)s
  AND u."місце" BETWEEN %(place_from)s AND %(place_to)s
ORDER BY z."дата" DESC, u."місце"
LIMIT %(lim)s;
