"""Оболочка / Оверлеи: тумблеры для будущих модулей поверх экрана.

Сейчас это рабочая панель настроек: состояние реально сохраняется в JSON
и переживает перезапуск. Сами оверлеи (остров, боковая панель, DND-режим) -
отдельная стадия разработки (см. README), здесь только их включение и описание.
"""
from __future__ import annotations

import customtkinter as ctk

import config
from core.storage import read_json, write_json
from ui import theme
from ui.base_tool import BaseTool

SETTINGS_PATH = config.DATA_DIR / "shell_settings.json"

DEFAULTS = {
    "island": False,
    "island_cpu": True,
    "island_ram": True,
    "island_media": True,
    "sidebar": False,
    "dnd_games": True,
}

ROWS = (
    ("island", "Динамический остров", "Плавающая плашка сверху экрана: медиаплеер, CPU/RAM, уведомления.", True),
    ("island_cpu", "  · показывать CPU/RAM", "Мини-индикаторы нагрузки внутри острова.", False),
    ("island_media", "  · показывать медиаплеер", "Что сейчас играет в Spotify/браузере/ВК и Я.Музыке (через системные медиа-клавиши).", False),
    ("sidebar", "Боковая панель быстрого доступа", "Тонкая полоска у края экрана: наведение выезжает список закреплённых инструментов.", True),
    ("dnd_games", "Режим «Не мешать» в играх", "Автоматически прятать остров и панель, когда активно полноэкранное приложение.", True),
)


class ShellSettingsTool(BaseTool):
    def build(self) -> None:
        self.state = {**DEFAULTS, **(read_json(SETTINGS_PATH, {}) or {})}
        self.switches: dict[str, ctk.CTkSwitch] = {}

        ctk.CTkLabel(self, text="Оболочка и оверлеи", font=theme.font(20, "bold"),
                     text_color=theme.CHAMPAGNE_LIGHT).pack(anchor="w")
        ctk.CTkLabel(self,
                     text="Эти переключатели сохраняются сразу. Сами оверлеи появятся на следующей стадии -\n"
                          "здесь вы заранее настраиваете, что они должны делать.",
                     font=theme.font(12), text_color=theme.TEXT_DIM, justify="left"
                     ).pack(anchor="w", pady=(4, 16))

        panel = ctk.CTkFrame(self, fg_color=theme.PANEL_ALT, border_width=1,
                             border_color=theme.METAL_LINE, corner_radius=theme.RADIUS_INNER)
        panel.pack(fill="both", expand=True)

        for i, (key, title, desc, is_header) in enumerate(ROWS):
            row = ctk.CTkFrame(panel, fg_color="transparent")
            row.pack(fill="x", padx=18, pady=(16 if i == 0 else 10, 0))
            text_col = ctk.CTkFrame(row, fg_color="transparent")
            text_col.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(text_col, text=title, font=theme.font(13, "bold" if is_header else "normal"),
                         text_color=theme.TEXT if is_header else theme.TEXT_DIM, anchor="w"
                         ).pack(fill="x")
            ctk.CTkLabel(text_col, text=desc, font=theme.font(11), text_color=theme.LABEL_DIM,
                         anchor="w", justify="left", wraplength=560).pack(fill="x")
            sw = ctk.CTkSwitch(row, text="", width=40,
                               progress_color=theme.CHAMPAGNE, button_color=theme.CHROME,
                               button_hover_color=theme.CHAMPAGNE_LIGHT, fg_color=theme.GRAPHITE,
                               command=lambda k=key: self._toggle(k))
            if self.state.get(key):
                sw.select()
            sw.pack(side="right")
            self.switches[key] = sw
            if i != len(ROWS) - 1:
                ctk.CTkFrame(panel, fg_color="#1C1C24", height=1
                            ).pack(fill="x", padx=18, pady=(12, 0))
        ctk.CTkFrame(panel, height=14, fg_color="transparent").pack()

    def _toggle(self, key: str) -> None:
        self.state[key] = bool(self.switches[key].get())
        write_json(SETTINGS_PATH, self.state)

    def on_close(self) -> None:
        write_json(SETTINGS_PATH, self.state)
