"""Центральные настройки путей и окружения.

Одна кодовая база для трёх сценариев запуска:
- локальная разработка (run.bat / uvicorn из репозитория);
- Docker (HOMETRACKER_DATA_DIR=/data, ресурсы внутри образа);
- Windows-десктоп (PyInstaller: ресурсы в sys._MEIPASS,
  данные в %LOCALAPPDATA%\\HomeTracker\\data).

Переменные окружения:
- HOMETRACKER_DATA_DIR — каталог с БД и маркером .seeded (если задан,
  перекрывает всё остальное). Useful для Docker и тестов.
"""
import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    """True, если работаем внутри собранного PyInstaller-приложения."""
    return getattr(sys, "frozen", False)


def resource_dir() -> Path:
    """Каталог с bundled-ресурсами (фронтенд dist/, seed-файл).

    В PyInstaller-сборке это sys._MEIPASS, куда упакованы dist/ и xlsx;
    в обычном запуске — корень репозитория (backend/app/ → два уровня вверх).
    """
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    """Каталог с БД (hometracker.db) и служебными маркерами.

    Приоритет: HOMETRACKER_DATA_DIR → %LOCALAPPDATA% (десктоп)
    → data/ рядом с репозиторием (текущее поведение при разработке).
    """
    env = os.environ.get("HOMETRACKER_DATA_DIR")
    if env:
        return Path(env)
    if is_frozen():
        base = os.environ.get("LOCALAPPDATA") or str(Path.home())
        return Path(base) / "HomeTracker" / "data"
    return resource_dir() / "data"


DATA_DIR = data_dir()
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Фото показаний счётчиков (вложения к записям журнала)
ATTACHMENTS_DIR = DATA_DIR / "attachments"
ATTACHMENTS_DIR.mkdir(parents=True, exist_ok=True)

RESOURCE_DIR = resource_dir()
