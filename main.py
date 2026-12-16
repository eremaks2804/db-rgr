"""Точка входу: створює Model (Database), View і Controller та запускає застосунок."""
import sys

from app.controller.controller import AppController
from app.model.database import Database
from app.view.console import ConsoleView


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # коректна кирилиця в консолі Windows
    try:
        AppController(Database(), ConsoleView()).run()
    except (KeyboardInterrupt, EOFError):
        print("\nРоботу перервано.")


if __name__ == "__main__":
    main()
