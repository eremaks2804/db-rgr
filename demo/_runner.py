"""Запуск застосунку із заздалегідь заданим уведенням (для демонстрації у звіті).

Кожне «введене» значення виводиться на екран так, ніби його набрано з клавіатури.
Працює справжній застосунок (main.py) з реальною базою даних.
"""
import builtins
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.model.database import Database  # noqa: E402


def query_one(sql_text: str, params=None):
    """Допоміжний запит для вибору id, з якими працює сценарій."""
    db = Database()
    db.connect()
    try:
        return db.execute(sql_text, params)[1][0]
    finally:
        db.close()


def run(inputs: list[str]) -> None:
    queue = list(inputs)

    def scripted_input(prompt: str = "") -> str:
        if not queue:
            raise EOFError
        value = queue.pop(0)
        print(f"{prompt}{value}")
        return value

    builtins.input = scripted_input
    import main
    main.main()
