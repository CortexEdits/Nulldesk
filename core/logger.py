"""Журнал ошибок: logs/error.log рядом с .exe (с ротацией)."""
from __future__ import annotations

import logging
import os
import sys
import threading
from logging.handlers import RotatingFileHandler

import config

_log = logging.getLogger("nulldesk")
_ready = False


def setup() -> None:
    """Подключает файл error.log и перехват необработанных исключений."""
    global _ready
    if _ready:
        return
    config.ensure_dirs()
    handler = RotatingFileHandler(config.ERROR_LOG, maxBytes=512_000, backupCount=2,
                                  encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    _log.addHandler(handler)
    _log.setLevel(logging.ERROR)
    _log.propagate = False

    def _hook(exc_type, exc, tb):
        if issubclass(exc_type, KeyboardInterrupt):
            return
        _log.error("Необработанное исключение", exc_info=(exc_type, exc, tb))

    sys.excepthook = _hook
    threading.excepthook = lambda a: _hook(a.exc_type, a.exc_value, a.exc_traceback)
    _ready = True


def log_exception(exc_type, exc, tb) -> None:
    _log.error("Ошибка", exc_info=(exc_type, exc, tb))


def log_current(msg: str = "Ошибка") -> None:
    """Записать исключение, которое обрабатывается прямо сейчас (внутри except)."""
    _log.error(msg, exc_info=True)


def fatal_box(text: str) -> None:
    """Сообщение об аварии для --windowed, где консоли нет."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, text, config.APP_NAME, 0x10)
        except Exception:
            pass
