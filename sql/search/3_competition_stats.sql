-- Пошук 3. Змагання за кількістю учасників певного віку (GROUP BY, 3 таблиці).
-- Параметри: title_pattern (рядок, шаблон ILIKE), birth_from/birth_to (діапазон дат народження),
--            res_from/res_to (діапазон результатів), lim.
SELECT z."назва",
       z."дата",
       z."міжнародне",
       count(*)                      AS "учасників",
       round(avg(u."результат"), 2)  AS "сер. результат",
       max(u."результат")            AS "макс. результат"
FROM "Змагання" z
JOIN "Участь"    u ON u."id змагання"   = z."id змагання"
JOIN "Спортсмен" s ON s."id спортсмена" = u."id спортсмена"
WHERE z."назва" ILIKE %(title_pattern)s
  AND s."Дата народження" BETWEEN %(birth_from)s AND %(birth_to)s
  AND u."результат"       BETWEEN %(res_from)s   AND %(res_to)s
GROUP BY z."id змагання", z."назва", z."дата", z."міжнародне"
ORDER BY "учасників" DESC, z."дата" DESC
LIMIT %(lim)s;
