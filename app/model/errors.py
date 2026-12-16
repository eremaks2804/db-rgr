"""Переклад помилок PostgreSQL у зрозумілі користувачу повідомлення.

Системний текст винятку користувачу не показується — лише записується в errors.log
для діагностики.
"""
import logging

import psycopg
from psycopg import errors

from app.config import LOG_FILE

logging.basicConfig(filename=LOG_FILE, level=logging.ERROR, encoding="utf-8",
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("rgr")


class AppError(Exception):
    """Помилка, повідомлення якої можна показати користувачу."""


_UNIQUE_MESSAGES = {
    "Команда": "Команда з такою назвою вже існує.",
    "Змагання": "Змагання з такою назвою в цю дату вже існує.",
    "Участь": "Цей спортсмен уже бере участь у цьому змаганні.",
}


def translate(exc: psycopg.Error, operation: str = "") -> AppError:
    """Перетворює виняток psycopg на AppError із людським текстом.

    operation: "insert" | "update" | "delete" | "" — уточнює повідомлення для FK.
    """
    log.error("op=%s sqlstate=%s: %s", operation, getattr(exc, "sqlstate", None), exc)
    diag = getattr(exc, "diag", None)
    table = getattr(diag, "table_name", None) or ""
    column = getattr(diag, "column_name", None) or ""

    if isinstance(exc, errors.UniqueViolation):
        return AppError(_UNIQUE_MESSAGES.get(table, "Запис із такими значеннями вже існує (порушено UNIQUE)."))

    if isinstance(exc, errors.ForeignKeyViolation):
        if operation == "delete":
            return AppError(
                f"Видалення заборонене: на цей запис посилаються рядки таблиці «{table}» "
                "(дія ON DELETE NO ACTION/RESTRICT). Спочатку видаліть або змініть пов'язані записи."
            )
        return AppError("Пов'язаний запис не знайдено: вказаний id не існує в батьківській таблиці.")

    if isinstance(exc, errors.CheckViolation):
        return AppError("Значення не пройшло перевірку CHECK (наприклад, місце має бути більше 0).")

    if isinstance(exc, errors.NotNullViolation):
        return AppError(f"Поле «{column}» є обов'язковим і не може бути порожнім.")

    if isinstance(exc, errors.StringDataRightTruncation):
        return AppError("Рядок задовгий для цього поля.")

    if isinstance(exc, errors.NumericValueOutOfRange):
        return AppError("Число виходить за допустимі межі поля.")

    if isinstance(exc, (errors.InvalidTextRepresentation, errors.InvalidDatetimeFormat,
                        errors.DatetimeFieldOverflow)):
        return AppError("Некоректний формат значення (перевірте id, дату або число).")

    if isinstance(exc, psycopg.OperationalError):
        return AppError("Немає з'єднання з базою даних. Перевірте, що PostgreSQL запущено і налаштування в .env правильні.")

    return AppError(f"Помилка бази даних (код {getattr(exc, 'sqlstate', '?')}). Подробиці — у файлі errors.log.")
