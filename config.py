"""Пути и константы приложения. Работает и из исходников, и из .exe (PyInstaller)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "NullDesk"
APP_VERSION = "0.3.0"

WINDOW_DEFAULT = "1180x740"
WINDOW_MIN = (1000, 660)

# Плотность частиц фона: 1.0 = ~520 частиц. На слабых ПК можно 0.6.
BG_DENSITY = 1.0
# Тонкие металлические «жилы» волны (3 линии). False - только частицы.
BG_STRANDS = True


def is_frozen() -> bool:
    """True, если запущено из .exe, собранного PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Папка рядом с .exe (в режиме разработки - папка проекта)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def resource_path(relative: str) -> Path:
    """Путь к ресурсу, вшитому в сборку (иконки и т.п.). В --onefile это sys._MEIPASS."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


def _pick_base_dir() -> Path:
    """Рядом с .exe, а если папка недоступна для записи - в %LOCALAPPDATA%."""
    base = app_dir()
    try:
        probe = base / ".write_test"
        probe.touch()
        probe.unlink()
        return base
    except OSError:
        root = Path(os.environ.get("LOCALAPPDATA", Path.home()))
        fallback = root / APP_NAME
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


BASE_DIR = _pick_base_dir()
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"

SETTINGS_FILE = DATA_DIR / "settings.json"
ERROR_LOG = LOG_DIR / "error.log"


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
