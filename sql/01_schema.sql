-- Схема БД «Спортивні змагання» (ЛР1 + доповнення для РГР)


CREATE TABLE "Команда" (
    "id команди" uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    "назва"      varchar(100) NOT NULL,
    "місто"      varchar(50)  NOT NULL,
    CONSTRAINT "Команда_назва_unique" UNIQUE ("назва")
);

CREATE TABLE "Спортсмен" (
    "id спортсмена"   uuid         PRIMARY KEY DEFAULT gen_random_uuid(),
    "ПІБ"             varchar(100) NOT NULL,
    "Дата народження" date         NOT NULL,
    "id команди"      uuid         NOT NULL,
    -- RESTRICT/NO ACTION: команду, у якій є спортсмени, видалити не можна
    CONSTRAINT "Спортсмен_id команди_fkey" FOREIGN KEY ("id команди")
        REFERENCES "Команда" ("id команди") ON DELETE NO ACTION
);

CREATE TABLE "Змагання" (
    "id змагання"  uuid         PRIMARY KEY DEFAULT gen_random_uuid(),
    "назва"        varchar(100) NOT NULL,
    "дата"         date         NOT NULL,
    "міжнародне"   boolean      NOT NULL DEFAULT false,   -- нове поле РГР
    CONSTRAINT "Змагання_назва_дата_unique" UNIQUE ("назва", "дата")
);

CREATE TABLE "Участь" (
    "id спортсмена" uuid NOT NULL,
    "id змагання"   uuid NOT NULL,
    "місце"         integer,
    "результат"     numeric(8,2),
    CONSTRAINT "Участь_pkey" PRIMARY KEY ("id спортсмена", "id змагання"),
    -- CASCADE: разом зі спортсменом / змаганням видаляються його участі
    CONSTRAINT "Участь_спортсмен_fk" FOREIGN KEY ("id спортсмена")
        REFERENCES "Спортсмен" ("id спортсмена") ON DELETE CASCADE,
    CONSTRAINT "Участь_змагання_fk" FOREIGN KEY ("id змагання")
        REFERENCES "Змагання" ("id змагання") ON DELETE CASCADE,
    CONSTRAINT "Участь_місце_check" CHECK ("місце" > 0)
);

-- Індекси під FK і пошукові запити (прискорюють JOIN на 100 000+ рядків)
CREATE INDEX "Спортсмен_id_команди_idx" ON "Спортсмен" ("id команди");
CREATE INDEX "Участь_id_змагання_idx"   ON "Участь" ("id змагання");
CREATE INDEX "Змагання_дата_idx"        ON "Змагання" ("дата");
