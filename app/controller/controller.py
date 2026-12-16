"""Контролер (Controller): сценарії роботи користувача.

Отримує введення від View, викликає Model і передає результат назад у View.
Усі помилки бази приходять сюди вже як AppError із зрозумілим текстом.
"""
from app.model.database import Database
from app.model.errors import AppError
from app.model.generator import GENERATORS, DataGenerator
from app.model.repository import TableRepository
from app.model.schema import TABLES, Column, Table
from app.model.search import QUERIES, SearchQuery, SearchService
from app.view.console import ConsoleView

PAGE_SIZE = 15


class AppController:
    def __init__(self, db: Database, view: ConsoleView):
        self.db = db
        self.view = view
        self.repos = {t.name: TableRepository(db, t) for t in TABLES}
        self.generator = DataGenerator(db)
        self.search = SearchService(db)

    # ================= головне меню =================
    def run(self) -> None:
        try:
            self.db.connect()
        except AppError as exc:
            self.view.error(str(exc))
            return
        self.view.success("Підключено до PostgreSQL.")
        try:
            while True:
                choice = self.view.menu("Спортивні змагання — головне меню", [
                    "Робота з таблицями (перегляд, додавання, редагування, видалення)",
                    "Генерація випадкових даних (SQL)",
                    "Пошук (параметризовані запити)",
                ], back_label="Вихід")
                if choice == -1:
                    break
                [self.tables_menu, self.generation_menu, self.search_menu][choice]()
        finally:
            self.db.close()
            self.view.info("До побачення!")

    def _safe(self, action, *args) -> None:
        """Виконує дію і показує зрозуміле повідомлення замість системного тексту помилки."""
        try:
            action(*args)
        except AppError as exc:
            self.view.error(str(exc))

    # ================= CRUD =================
    def tables_menu(self) -> None:
        while True:
            idx = self.view.menu("Оберіть таблицю", [t.title for t in TABLES])
            if idx == -1:
                return
            self.table_actions(TABLES[idx])

    def table_actions(self, table: Table) -> None:
        repo = self.repos[table.name]
        actions = [self.browse, self.add, self.edit, self.delete]
        while True:
            idx = self.view.menu(f"Таблиця «{table.name}»",
                                 ["Переглянути записи", "Додати запис", "Редагувати запис", "Видалити запис"])
            if idx == -1:
                return
            self._safe(actions[idx], repo)

    def browse(self, repo: TableRepository) -> None:
        total = repo.count()
        page = 0
        while True:
            columns, rows = repo.page(PAGE_SIZE, page * PAGE_SIZE)
            pages = max(1, -(-total // PAGE_SIZE))
            self.view.title(f"{repo.table.name}: сторінка {page + 1} з {pages}, усього записів {total}")
            self.view.table(columns, rows, short_uuid=True)
            self.view.info("id показано скорочено (8 символів) — його можна вводити замість повного.")
            cmd = input("[Enter] далі, [p] назад, [номер] сторінка, [q] вихід: ").strip().lower()
            if cmd == "q":
                return
            if cmd == "p":
                page = max(0, page - 1)
            elif cmd.isdigit():
                page = min(max(0, int(cmd) - 1), pages - 1)
            else:
                page = min(page + 1, pages - 1)

    def _ask_fk(self, repo: TableRepository, column: Column, keep_current: bool = False):
        """Запитує id з іншої таблиці і перевіряє, що такий запис існує (дозволено початок id)."""
        ref_table, ref_col = column.references
        while True:
            raw = self.view.ask(f"{column.name} (id з таблиці «{ref_table}»)", "uuid", keep_current=keep_current)
            if raw is ...:
                return ...
            try:
                return repo.resolve_id(ref_table, ref_col, raw)
            except AppError as exc:
                self.view.error(str(exc))

    def _ask_column(self, repo: TableRepository, column: Column, keep_current: bool = False):
        if column.references:
            return self._ask_fk(repo, column, keep_current)
        default = False if (column.type == "bool" and not keep_current) else None
        return self.view.ask(column.name, column.type, max_length=column.max_length,
                             nullable=column.nullable, default=default, keep_current=keep_current)

    def _ask_pk(self, repo: TableRepository) -> tuple:
        """Запитує первинний ключ запису (для «Участі» — два id)."""
        values = []
        for name in repo.table.pk:
            column = repo.table.column(name)
            ref_table, ref_col = column.references or (repo.table.name, name)
            raw = self.view.ask(f"{name} (повний або перші символи)", "uuid")
            values.append(repo.resolve_id(ref_table, ref_col, raw))
        return tuple(values)

    def add(self, repo: TableRepository) -> None:
        self.view.title(f"Новий запис у «{repo.table.name}»")
        values = {}
        for column in repo.table.columns:
            if column.type == "uuid" and column.has_default:
                continue                      # id генерує база (gen_random_uuid())
            values[column.name] = self._ask_column(repo, column)
        pk = repo.insert(values)
        self.view.success(f"Запис додано. Ключ: {', '.join(map(str, pk))}")

    def edit(self, repo: TableRepository) -> None:
        self.view.title(f"Редагування запису в «{repo.table.name}»")
        pk = self._ask_pk(repo)
        record = repo.get(pk)
        if record is None:
            raise AppError("Запис із таким ключем не знайдено.")
        self.view.record(record)
        changes = {}
        for column in repo.table.editable_columns:
            value = self._ask_column(repo, column, keep_current=True)
            if value is not ...:
                changes[column.name] = value
        if not changes:
            self.view.info("Змін немає.")
            return
        repo.update(pk, changes)
        self.view.success("Запис оновлено.")

    def delete(self, repo: TableRepository) -> None:
        self.view.title(f"Видалення запису з «{repo.table.name}»")
        pk = self._ask_pk(repo)
        record = repo.get(pk)
        if record is None:
            raise AppError("Запис із таким ключем не знайдено.")
        self.view.record(record)
        if repo.table.cascade_children:
            self.view.info("Увага: пов'язані записи «Участь» буде видалено автоматично (ON DELETE CASCADE).")
        if not self.view.confirm("Видалити цей запис?"):
            self.view.info("Скасовано.")
            return
        deleted, cascaded = repo.delete(pk)
        self.view.success(f"Видалено записів: {deleted}.")
        for child, n in cascaded.items():
            self.view.info(f"Разом із ним каскадно видалено записів у «{child}»: {n}.")

    # ================= генерація =================
    def generation_menu(self) -> None:
        names = list(GENERATORS)
        while True:
            self.view.info("\nПорядок: спочатку команди, потім спортсмени і змагання, наостанок участь "
                           "(дочірні таблиці беруть id з уже наявних записів).")
            idx = self.view.menu("Генерація даних", [f"Таблиця «{n}»" for n in names])
            if idx == -1:
                return
            self._safe(self.generate, names[idx])

    def generate(self, table_name: str) -> None:
        count = self.view.ask_positive_int(f"Скільки записів згенерувати для «{table_name}»", default=1000)
        inserted, ms = self.generator.generate(table_name, count)
        if inserted == 0:
            self.view.error("Не вставлено жодного запису. Перевірте, що батьківські таблиці не порожні.")
            return
        self.view.success(f"Згенеровано записів: {inserted} з {count}. Час: {ms:.2f} мс")
        if inserted < count:
            self.view.info("Частину рядків пропущено, бо випадкові значення збіглися з наявними (UNIQUE/PK).")
        self.view.info(f"Тепер у таблиці «{table_name}»: {self.repos[table_name].count()} записів.")

    # ================= пошук =================
    def search_menu(self) -> None:
        while True:
            idx = self.view.menu("Пошук", [q.title for q in QUERIES])
            if idx == -1:
                return
            self._safe(self.run_search, QUERIES[idx])

    def run_search(self, query: SearchQuery) -> None:
        self.view.title(query.title)
        values = {}
        for p in query.params:
            value = self.view.ask(p.prompt, p.type, default=p.default)
            if p.type == "text_pattern" and "%" not in value and "_" not in value:
                value = f"%{value}%"          # без шаблонних символів шукаємо входження
            values[p.name] = value
        limit = self.view.ask_positive_int("Скільки рядків показати", default=20, maximum=1000)
        columns, rows, ms = self.search.run(query, values, limit)
        self.view.table(columns, rows)
        self.view.timing(len(rows), ms)
        self.view.pause()
