"""CRUD-операції над таблицями БД.

Імена таблиць і колонок беруться з метаданих (schema.py) і вставляються через
psycopg.sql.Identifier — це безпечне екранування ідентифікаторів.
Усі значення від користувача передаються лише параметрами (%s).
"""
import re

from psycopg import sql

from app.model.database import Database
from app.model.errors import AppError
from app.model.schema import Table

_UUID_PREFIX = re.compile(r"^[0-9a-fA-F-]{4,36}$")


def _ident_list(names) -> sql.Composed:
    return sql.SQL(", ").join(sql.Identifier(n) for n in names)


def _pk_condition(table: Table) -> sql.Composed:
    return sql.SQL(" AND ").join(
        sql.SQL("{} = %s").format(sql.Identifier(col)) for col in table.pk
    )


class TableRepository:
    def __init__(self, db: Database, table: Table):
        self.db = db
        self.table = table

    # ---------- читання ----------
    def count(self) -> int:
        q = sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(self.table.name))
        return self.db.execute(q)[1][0][0]

    def page(self, limit: int, offset: int):
        q = sql.SQL("SELECT {cols} FROM {tbl} ORDER BY {order} LIMIT %s OFFSET %s").format(
            cols=_ident_list(c.name for c in self.table.columns),
            tbl=sql.Identifier(self.table.name),
            order=sql.Identifier(self.table.order_by),
        )
        columns, rows, _, _ = self.db.execute(q, (limit, offset))
        return columns, rows

    def get(self, pk_values: tuple):
        q = sql.SQL("SELECT {cols} FROM {tbl} WHERE {cond}").format(
            cols=_ident_list(c.name for c in self.table.columns),
            tbl=sql.Identifier(self.table.name),
            cond=_pk_condition(self.table),
        )
        columns, rows, _, _ = self.db.execute(q, pk_values)
        return dict(zip(columns, rows[0])) if rows else None

    # ---------- зміна ----------
    def insert(self, values: dict):
        q = sql.SQL("INSERT INTO {tbl} ({cols}) VALUES ({vals}) RETURNING {pk}").format(
            tbl=sql.Identifier(self.table.name),
            cols=_ident_list(values.keys()),
            vals=sql.SQL(", ").join(sql.Placeholder() for _ in values),
            pk=_ident_list(self.table.pk),
        )
        return self.db.execute(q, tuple(values.values()), operation="insert")[1][0]

    def update(self, pk_values: tuple, values: dict) -> int:
        if not values:
            return 0
        q = sql.SQL("UPDATE {tbl} SET {assign} WHERE {cond}").format(
            tbl=sql.Identifier(self.table.name),
            assign=sql.SQL(", ").join(
                sql.SQL("{} = %s").format(sql.Identifier(k)) for k in values
            ),
            cond=_pk_condition(self.table),
        )
        return self.db.execute(q, tuple(values.values()) + tuple(pk_values), operation="update")[2]

    def delete(self, pk_values: tuple):
        """Видаляє запис. Повертає (кількість видалених, {дочірня таблиця: скільки видалено каскадом}).

        Кількість дочірніх рядків рахується в тій самій транзакції перед видаленням:
        саме їх видалить PostgreSQL за правилом ON DELETE CASCADE.
        """
        cascaded = {}
        with self.db.transaction():
            for child_table, fk_column in self.table.cascade_children:
                q = sql.SQL("SELECT count(*) FROM {} WHERE {} = %s").format(
                    sql.Identifier(child_table), sql.Identifier(fk_column))
                cascaded[child_table] = self.db.execute(q, pk_values)[1][0][0]
            q = sql.SQL("DELETE FROM {tbl} WHERE {cond}").format(
                tbl=sql.Identifier(self.table.name), cond=_pk_condition(self.table))
            deleted = self.db.execute(q, pk_values, operation="delete")[2]
        return deleted, (cascaded if deleted else {})

    # ---------- допоміжне ----------
    def resolve_id(self, table_name: str, column: str, text: str) -> str:
        """Знаходить повний UUID за повним значенням або його початком (від 4 символів)."""
        text = text.strip()
        if not _UUID_PREFIX.match(text):
            raise AppError("Id має складатися з шістнадцяткових символів (0-9, a-f) і дефісів.")
        q = sql.SQL("SELECT {col}::text FROM {tbl} WHERE {col}::text LIKE %s LIMIT 2").format(
            col=sql.Identifier(column), tbl=sql.Identifier(table_name))
        rows = self.db.execute(q, (text.lower() + "%",))[1]
        if not rows:
            raise AppError(f"У таблиці «{table_name}» немає запису з id, що починається на «{text}».")
        if len(rows) > 1:
            raise AppError("Знайдено кілька записів з таким початком id — введіть більше символів.")
        return rows[0][0]
