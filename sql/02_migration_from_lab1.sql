-- Міграція бази з ЛР1 до схеми РГР. Запускати ОДИН раз у pgAdmin (Query Tool) на базі з таблицями ЛР1.

BEGIN;

-- 1) Логічний атрибут для пошуку True/False
ALTER TABLE "Змагання"
    ADD COLUMN IF NOT EXISTS "міжнародне" boolean NOT NULL DEFAULT false;

-- 2) Зовнішні ключі таблиці «Участь» -> ON DELETE CASCADE
--    (видаляємо наявні FK, хоч би як вони називалися, і створюємо заново)
DO $$
DECLARE c record;
BEGIN
    FOR c IN SELECT conname FROM pg_constraint
             WHERE conrelid = '"Участь"'::regclass AND contype = 'f'
    LOOP
        EXECUTE format('ALTER TABLE "Участь" DROP CONSTRAINT %I', c.conname);
    END LOOP;
END $$;

ALTER TABLE "Участь"
    ADD CONSTRAINT "Участь_спортсмен_fk" FOREIGN KEY ("id спортсмена")
        REFERENCES "Спортсмен" ("id спортсмена") ON DELETE CASCADE,
    ADD CONSTRAINT "Участь_змагання_fk" FOREIGN KEY ("id змагання")
        REFERENCES "Змагання" ("id змагання") ON DELETE CASCADE;

-- 3) Індекси для швидкого пошуку на великих обсягах
CREATE INDEX IF NOT EXISTS "Спортсмен_id_команди_idx" ON "Спортсмен" ("id команди");
CREATE INDEX IF NOT EXISTS "Участь_id_змагання_idx"   ON "Участь" ("id змагання");
CREATE INDEX IF NOT EXISTS "Змагання_дата_idx"        ON "Змагання" ("дата");

COMMIT;
