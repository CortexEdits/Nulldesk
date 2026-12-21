"""Реестр инструментов. Чтобы добавить новый - дописать ToolSpec и создать модуль."""
from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module


@dataclass(frozen=True)
class ToolSpec:
    id: str
    title: str
    subtitle: str
    glyph: str
    module: str
    cls: str
    stage: int
    group: str = ""      # заголовок секции в боковом меню


TOOL_SPECS: tuple[ToolSpec, ...] = (
    ToolSpec("home", "Главная", "Обзор и состояние приложения", "⌂", "tools.home", "HomeTool", 1),
    ToolSpec("notes", "Заметки", "Быстрые записи с автосохранением", "✎", "tools.notes", "NotesTool", 2, "УТИЛИТЫ"),
    ToolSpec("passwords", "Пароли", "Генератор надёжных паролей", "⚿", "tools.passwords", "PasswordTool", 2),
    ToolSpec("calculator", "Калькулятор", "Выражения и быстрые вычисления", "∑", "tools.calculator", "CalculatorTool", 2),
    ToolSpec("converter", "Конвертер", "Длина, вес, данные, температура", "⇄", "tools.converter", "ConverterTool", 2),
    ToolSpec("sysmon", "Мониторинг", "CPU, RAM и диски в реальном времени", "◔", "tools.sysmon", "SysMonTool", 3, "СИСТЕМА"),
    ToolSpec("launcher", "Запуск", "Быстрый старт избранных программ", "➤", "tools.launcher", "LauncherTool", 3),
    ToolSpec("renamer", "Переименование", "Массовое переименование с предпросмотром", "✦", "tools.renamer", "RenamerTool", 4, "ФАЙЛЫ"),
    ToolSpec("sorter", "Сортировка", "Раскладка папки по типам файлов", "▤", "tools.sorter", "SorterTool", 4),
    ToolSpec("shell", "Оболочка", "Остров, боковая панель, режим «Не мешать»", "◈",
             "tools.shell_settings", "ShellSettingsTool", 5, "ОБОЛОЧКА"),
)


def load_tool_class(spec: ToolSpec):
    """Класс инструмента или None, если модуль ещё не написан."""
    try:
        module = import_module(spec.module)
    except ModuleNotFoundError as exc:
        if exc.name == spec.module:
            return None
        raise
    return getattr(module, spec.cls)
