"""Консольне представлення (View): меню, уведення з перевіркою формату, виведення таблиць.

View нічого не знає про SQL і базу даних — лише показує дані та зчитує введення.
"""
import datetime as dt
from decimal import Decimal, InvalidOperation

NULL_INPUT = "-"            # уведення «-» означає порожнє значення (NULL)
MAX_CELL = 32


class InputError(ValueError):
    pass


def parse_value(raw: str, type_: str, max_length: int | None = None):
    """Перетворює рядок на значення Python потрібного типу або кидає InputError."""
    raw = raw.strip()
    if type_ in ("text", "text_pattern"):
        if type_ == "text" and not raw:
            raise InputError("значення не може бути порожнім")
        if max_length and len(raw) > max_length:
            raise InputError(f"не більше {max_length} символів")
        return raw
    if type_ == "date":
        try:
            return dt.date.fromisoformat(raw)
        except ValueError:
            raise InputError("дата у форматі РРРР-ММ-ДД, наприклад 2004-09-03") from None
    if type_ == "int":
        try:
            return int(raw)
        except ValueError:
            raise InputError("потрібне ціле число") from None
    if type_ == "decimal":
        try:
            return Decimal(raw.replace(",", "."))
        except InvalidOperation:
            raise InputError("потрібне число, наприклад 11.40") from None
    if type_ == "bool":
        low = raw.lower()
        if low in ("так", "т", "true", "t", "1", "yes", "y"):
            return True
        if low in ("ні", "н", "false", "f", "0", "no", "n"):
            return False
        raise InputError("введіть «так» або «ні»")
    if type_ == "uuid":
        if not raw:
            raise InputError("введіть id")
        return raw
    raise InputError(f"невідомий тип {type_}")


def _fmt(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "так" if value else "ні"
    text = str(value)
    return text if len(text) <= MAX_CELL else text[: MAX_CELL - 1] + "…"


class ConsoleView:
    # ---------- загальне ----------
    def title(self, text: str) -> None:
        print(f"\n=== {text} ===")

    def info(self, text: str) -> None:
        print(text)

    def success(self, text: str) -> None:
        print(f"✔ {text}")

    def error(self, text: str) -> None:
        print(f"✖ {text}")

    def menu(self, title: str, items: list[str], back_label: str = "Назад") -> int:
        """Показує нумероване меню. Повертає індекс пункту (0..n-1) або -1 для «0. Назад»."""
        self.title(title)
        for i, item in enumerate(items, 1):
            print(f"{i}. {item}")
        print(f"0. {back_label}")
        while True:
            choice = input("> ").strip()
            if choice.isdigit() and 0 <= int(choice) <= len(items):
                return int(choice) - 1
            self.error(f"Введіть число від 0 до {len(items)}.")

    # ---------- уведення ----------
    def ask(self, prompt: str, type_: str, *, max_length=None, nullable=False,
            default=None, keep_current=False):
        """Запитує значення, поки не буде введено коректне.

        default       — значення за замовчуванням (Enter);
        keep_current  — Enter означає «не змінювати» (повертає ...);
        nullable      — «-» означає NULL.
        """
        hints = []
        if default is not None:
            hints.append(f"Enter = {_fmt(default)}")
        if keep_current:
            hints.append("Enter = без змін")
        if nullable:
            hints.append(f"«{NULL_INPUT}» = порожньо")
        suffix = f" [{'; '.join(hints)}]" if hints else ""
        while True:
            raw = input(f"{prompt}{suffix}: ")
            if not raw.strip():
                if keep_current:
                    return ...
                if default is not None:
                    raw = str(default)
            if nullable and raw.strip() == NULL_INPUT:
                return None
            try:
                return parse_value(raw, type_, max_length)
            except InputError as exc:
                self.error(f"Некоректне значення: {exc}.")

    def ask_positive_int(self, prompt: str, default: int | None = None, maximum: int = 10_000_000) -> int:
        while True:
            value = self.ask(prompt, "int", default=default)
            if 0 < value <= maximum:
                return value
            self.error(f"Потрібне число від 1 до {maximum}.")

    def confirm(self, prompt: str) -> bool:
        return self.ask(f"{prompt} (так/ні)", "bool", default="ні")

    # ---------- виведення ----------
    def table(self, columns: list[str], rows: list[tuple], short_uuid: bool = False) -> None:
        if not rows:
            print("(немає записів)")
            return

        def cell(v):
            if short_uuid and hasattr(v, "hex") and len(str(v)) == 36:
                return str(v)[:8]          # короткий id: його можна ввести замість повного
            return _fmt(v)

        data = [[cell(v) for v in row] for row in rows]
        widths = [max(len(c), *(len(r[i]) for r in data)) for i, c in enumerate(columns)]
        line = "-+-".join("-" * w for w in widths)
        print(" | ".join(c.ljust(w) for c, w in zip(columns, widths)))
        print(line)
        for r in data:
            print(" | ".join(v.ljust(w) for v, w in zip(r, widths)))

    def record(self, record: dict) -> None:
        width = max(len(k) for k in record)
        for k, v in record.items():
            print(f"  {k.ljust(width)} : {_fmt(v)}")

    def timing(self, rows: int, ms: float) -> None:
        print(f"Знайдено рядків: {rows}. Час виконання запиту: {ms:.2f} мс")

    def pause(self) -> None:
        input("\nНатисніть Enter, щоб продовжити...")
