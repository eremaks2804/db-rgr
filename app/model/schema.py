"""Опис таблиць БД, з яким працює застосунок (метадані, не ORM).

Типи колонок: uuid, text, date, int, decimal, bool.
Обмеження цілісності задає сама база (01_schema.sql); тут — лише те, що потрібно
для побудови форм уведення та SQL-запитів.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Column:
    name: str
    type: str
    nullable: bool = False
    has_default: bool = False          # значення генерує БД (DEFAULT gen_random_uuid())
    max_length: int | None = None
    references: tuple[str, str] | None = None   # (таблиця, колонка) для FK


@dataclass(frozen=True)
class Table:
    name: str
    title: str
    columns: tuple[Column, ...]
    pk: tuple[str, ...]
    order_by: str
    # дочірні таблиці з ON DELETE CASCADE: (таблиця, колонка FK)
    cascade_children: tuple[tuple[str, str], ...] = field(default=())

    def column(self, name: str) -> Column:
        return next(c for c in self.columns if c.name == name)

    @property
    def editable_columns(self) -> list[Column]:
        """Колонки, які можна змінювати при редагуванні (усі, крім первинного ключа)."""
        return [c for c in self.columns if c.name not in self.pk]


TEAM = Table(
    name="Команда", title="Команди",
    columns=(
        Column("id команди", "uuid", has_default=True),
        Column("назва", "text", max_length=100),
        Column("місто", "text", max_length=50),
    ),
    pk=("id команди",), order_by="назва",
)

ATHLETE = Table(
    name="Спортсмен", title="Спортсмени",
    columns=(
        Column("id спортсмена", "uuid", has_default=True),
        Column("ПІБ", "text", max_length=100),
        Column("Дата народження", "date"),
        Column("id команди", "uuid", references=("Команда", "id команди")),
    ),
    pk=("id спортсмена",), order_by="ПІБ",
    cascade_children=(("Участь", "id спортсмена"),),
)

COMPETITION = Table(
    name="Змагання", title="Змагання",
    columns=(
        Column("id змагання", "uuid", has_default=True),
        Column("назва", "text", max_length=100),
        Column("дата", "date"),
        Column("міжнародне", "bool", has_default=True),
    ),
    pk=("id змагання",), order_by="дата",
    cascade_children=(("Участь", "id змагання"),),
)

PARTICIPATION = Table(
    name="Участь", title="Участь у змаганнях",
    columns=(
        Column("id спортсмена", "uuid", references=("Спортсмен", "id спортсмена")),
        Column("id змагання", "uuid", references=("Змагання", "id змагання")),
        Column("місце", "int", nullable=True),
        Column("результат", "decimal", nullable=True),
    ),
    pk=("id спортсмена", "id змагання"), order_by="id змагання",
)

TABLES: tuple[Table, ...] = (TEAM, ATHLETE, COMPETITION, PARTICIPATION)
