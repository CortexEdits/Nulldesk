"""Базовый класс инструмента и заглушка для модулей, которых ещё нет."""
from __future__ import annotations

import math

import customtkinter as ctk

from ui import theme
from ui.anim import mix


class BaseTool(ctk.CTkFrame):
    """Все инструменты наследуются отсюда. Переопределяйте build() и хуки."""

    def __init__(self, master, app) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.build()

    def build(self) -> None: ...
    def on_show(self) -> None: ...
    def on_hide(self) -> None: ...
    def on_close(self) -> None: ...   # сохранить данные перед выходом


class PlaceholderTool(BaseTool):
    def __init__(self, master, app, spec, note: str = "") -> None:
        self.spec = spec
        self.note = note
        super().__init__(master, app)

    def build(self) -> None:
        self._job = None
        self._phase = 0.0
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.place(relx=0.5, rely=0.45, anchor="center")
        self._glyph = ctk.CTkLabel(box, text=self.spec.glyph, font=theme.font(52),
                                   text_color=theme.CHAMPAGNE)
        self._glyph.pack()
        ctk.CTkLabel(box, text=self.spec.title, font=theme.font(22, "bold"),
                     text_color=theme.CHAMPAGNE_LIGHT).pack(pady=(8, 2))
        ctk.CTkLabel(box, text=f"Модуль появится на этапе {self.spec.stage}",
                     font=theme.font(13), text_color=theme.TEXT_DIM).pack()
        if self.note:
            ctk.CTkLabel(box, text="Ошибка загрузки модуля:\n" + self.note[-400:],
                         font=theme.font(11), text_color="#C27C7C",
                         wraplength=520, justify="left").pack(pady=(14, 0))

    def _pulse(self) -> None:
        """Мягкое «дыхание» глифа: хром <-> шампань."""
        self._phase += 0.12
        k = math.sin(self._phase) * 0.5 + 0.5
        self._glyph.configure(text_color=mix(theme.CHROME_DIM, theme.CHAMPAGNE_LIGHT, k))
        self._job = self.after(70, self._pulse)

    def on_show(self) -> None:
        if self._job is None:
            self._pulse()

    def on_hide(self) -> None:
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None

    def on_close(self) -> None:
        self.on_hide()
