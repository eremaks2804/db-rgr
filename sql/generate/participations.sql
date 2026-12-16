-- Генерація участей. Параметр: %(count)s.
-- Обидва FK беруться з масивів наявних id спортсменів і змагань.
-- PK (id спортсмена, id змагання): повторні пари пропускає ON CONFLICT DO NOTHING.
-- CHECK ("місце" > 0): місце = 1..50. Результат — число з 2 знаками в межах numeric(8,2).
WITH a AS (SELECT array_agg("id спортсмена") AS ids FROM "Спортсмен"),
     c AS (SELECT array_agg("id змагання")   AS ids FROM "Змагання")
INSERT INTO "Участь" ("id спортсмена", "id змагання", "місце", "результат")
SELECT a.ids[1 + floor(random() * array_length(a.ids, 1))::int],
       c.ids[1 + floor(random() * array_length(c.ids, 1))::int],
       1 + floor(random() * 50)::int,
       round((9 + random() * 6)::numeric, 2)
FROM generate_series(1, %(count)s), a, c
WHERE array_length(a.ids, 1) > 0 AND array_length(c.ids, 1) > 0
ON CONFLICT ("id спортсмена", "id змагання") DO NOTHING;
