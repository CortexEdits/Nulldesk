"""Главная: дашборд-шапка с живыми чипами, карточки инструментов, статус фона.

Стиль ориентирован на присланные референсы (тёмный дашборд, чипы-тикеры,
аватар, лёгкий график), но цвета и формы - фирменные NullDesk (графит,
хром, шампань + акцентные фиолетовый/бирюзовый только в чипах статистики).
"""
from __future__ import annotations

from datetime import datetime

import customtkinter as ctk

try:
    import psutil
except ImportError:  # на случай отсутствия пакета в dev-окружении
    psutil = None

from tools.registry import TOOL_SPECS
from ui import theme
from ui.anim import Smoother, mix
from ui.base_tool import BaseTool

GREETINGS = (
    (5, "Доброй ночи"), (11, "Доброе утро"), (17, "Добрый день"), (24, "Добрый вечер"),
)


def _greeting() -> str:
    h = datetime.now().hour
    return next(text for hour, text in GREETINGS if h < hour)


class HomeTool(BaseTool):
    def build(self) -> None:
        self._job = None
        self._cards: dict[str, ctk.CTkFrame] = {}
        self._sm = Smoother(self, self._paint_cards, rate=16.0)

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                        scrollbar_button_color=theme.METAL_LINE,
                                        scrollbar_button_hover_color=theme.METAL_LINE_HI)
        scroll.pack(fill="both", expand=True)
        self._root = scroll

        self._build_header()
        self._build_chips()
        self._build_grid()
        self._build_footer()

    # ---------- шапка ----------
    def _build_header(self) -> None:
        bar = ctk.CTkFrame(self._root, fg_color="transparent")
        bar.pack(fill="x")

        search = ctk.CTkFrame(bar, fg_color=theme.PANEL_ALT, border_width=1,
                              border_color=theme.METAL_LINE, corner_radius=18, height=36)
        search.pack(side="left", fill="x", expand=True)
        search.pack_propagate(False)
        ctk.CTkLabel(search, text="⌕   Поиск инструмента...", font=theme.font(12),
                     text_color=theme.LABEL_DIM, anchor="w").pack(fill="both", expand=True, padx=14)

        avatar = ctk.CTkFrame(bar, fg_color=theme.PANEL_ALT, border_width=1,
                              border_color=theme.METAL_LINE_HI, corner_radius=18,
                              width=36, height=36)
        avatar.pack(side="right", padx=(10, 0))
        avatar.pack_propagate(False)
        ctk.CTkLabel(avatar, text="ND", font=theme.font(12, "bold"),
                     text_color=theme.CHAMPAGNE_LIGHT).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(self._root, text=f"{_greeting()}, админ", font=theme.font(22, "bold"),
                     text_color=theme.CHAMPAGNE_LIGHT).pack(anchor="w", pady=(18, 0))
        ctk.CTkLabel(self._root, text="Вот что сейчас происходит в системе.",
                     font=theme.font(13), text_color=theme.TEXT_DIM).pack(anchor="w", pady=(2, 14))

    # ---------- живые чипы ----------
    def _build_chips(self) -> None:
        row = ctk.CTkFrame(self._root, fg_color="transparent")
        row.pack(fill="x", pady=(0, 14))
        self._chip_cpu = self._chip(row, "CPU", "— %", theme.TEAL)
        self._chip_ram = self._chip(row, "RAM", "— %", theme.VIOLET)
        self._chip_time = self._chip(row, "Время", "--:--:--", theme.CHAMPAGNE)

    def _chip(self, parent, label: str, value: str, dot_color: str) -> ctk.CTkLabel:
        box = ctk.CTkFrame(parent, fg_color=theme.PANEL_ALT, border_width=1,
                           border_color=theme.METAL_LINE, corner_radius=12)
        box.pack(side="left", padx=(0, 8))
        inner = ctk.CTkFrame(box, fg_color="transparent")
        inner.pack(padx=14, pady=8)
        dot = ctk.CTkFrame(inner, fg_color=dot_color, width=7, height=7, corner_radius=4)
        dot.pack(side="left", pady=2)
        ctk.CTkLabel(inner, text=f"  {label}", font=theme.font(11), text_color=theme.LABEL_DIM
                    ).pack(side="left")
        val = ctk.CTkLabel(inner, text=f"  {value}", font=theme.font(13, "bold"),
                           text_color=theme.TEXT)
        val.pack(side="left")
        return val

    def _refresh_chips(self) -> None:
        if psutil is not None:
            try:
                self._chip_cpu.configure(text=f"  {psutil.cpu_percent():.0f} %")
                self._chip_ram.configure(text=f"  {psutil.virtual_memory().percent:.0f} %")
            except Exception:
                pass
        self._chip_time.configure(text="  " + datetime.now().strftime("%H:%M:%S"))
        self._job = self.after(1000, self._refresh_chips)

    # ---------- карточки инструментов ----------
    def _build_grid(self) -> None:
        grid = ctk.CTkFrame(self._root, fg_color="transparent")
        grid.pack(fill="x")
        cols = 4
        for c in range(cols):
            grid.grid_columnconfigure(c, weight=1, uniform="cards")
        accents = [theme.CHAMPAGNE, theme.TEAL, theme.VIOLET, theme.CHROME]
        for i, spec in enumerate(TOOL_SPECS[1:]):
            accent = accents[i % len(accents)]
            self._tool_card(grid, spec, i, accent).grid(
                row=i // cols, column=i % cols, padx=5, pady=5, sticky="nsew")

    def _tool_card(self, parent, spec, idx: int, accent: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, fg_color=theme.PANEL_ALT, border_width=1,
                            border_color=theme.METAL_LINE, corner_radius=14)
        key = f"c{idx}"
        self._cards[key] = card

        ctk.CTkFrame(card, fg_color=accent, width=28, height=3, corner_radius=2
                    ).pack(anchor="w", padx=16, pady=(14, 8))
        ctk.CTkLabel(card, text=spec.glyph, font=theme.font(22),
                     text_color=accent, anchor="w").pack(fill="x", padx=16)
        ctk.CTkLabel(card, text=spec.title, font=theme.font(14, "bold"),
                     text_color=theme.CHAMPAGNE_LIGHT, anchor="w"
                     ).pack(fill="x", padx=16, pady=(6, 0))
        ctk.CTkLabel(card, text=spec.subtitle, font=theme.font(11), text_color=theme.TEXT_DIM,
                     anchor="w", justify="left", wraplength=150
                     ).pack(fill="x", padx=16)
        ctk.CTkLabel(card, text=f"этап {spec.stage}", font=theme.font(10),
                     text_color=theme.CHROME_DIM, fg_color="#17171F", corner_radius=9,
                     width=56, height=20, anchor="center"
                     ).pack(anchor="w", padx=16, pady=(8, 14))

        for w in (card, *card.winfo_children()):
            w.bind("<Button-1>", lambda _e, sid=spec.id: self.app.navigate(sid))
            w.bind("<Enter>", lambda _e, k=key: self._sm.set(k, 1.0))
            w.bind("<Leave>", lambda _e, k=key: self._on_leave(k))
            try:
                w.configure(cursor="hand2")
            except Exception:
                pass
        return card

    def _on_leave(self, key: str) -> None:
        """Leave приходит и при заходе на дочерний виджет - проверяем, где курсор."""
        card = self._cards[key]
        try:
            x, y = card.winfo_pointerxy()
            if (card.winfo_rootx() <= x < card.winfo_rootx() + card.winfo_width()
                    and card.winfo_rooty() <= y < card.winfo_rooty() + card.winfo_height()):
                return
        except Exception:
            pass
        self._sm.set(key, 0.0)

    def _paint_cards(self, changed: list) -> None:
        for key in changed:
            card = self._cards.get(key)
            if card is None:
                continue
            v = self._sm.get(key)
            card.configure(border_color=mix(theme.METAL_LINE, theme.METAL_LINE_HI, v),
                           fg_color=mix(theme.PANEL_ALT, theme.PANEL_HOVER, v))

    # ---------- низ: статус фона ----------
    def _build_footer(self) -> None:
        panel = ctk.CTkFrame(self._root, fg_color=theme.PANEL_ALT, border_width=1,
                             border_color=theme.METAL_LINE, corner_radius=theme.RADIUS_INNER)
        panel.pack(fill="x", padx=5, pady=(14, 18))
        row = ctk.CTkFrame(panel, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)

        self.switch = ctk.CTkSwitch(
            row, text="Анимация фона", command=self._toggle_bg,
            progress_color=theme.CHAMPAGNE, button_color=theme.CHROME,
            button_hover_color=theme.CHAMPAGNE_LIGHT, fg_color=theme.GRAPHITE,
            text_color=theme.TEXT, font=theme.font(13))
        self.switch.select()
        self.switch.pack(side="left")

        self.stats = ctk.CTkLabel(row, text="", font=theme.font(12),
                                  text_color=theme.TEXT_DIM)
        self.stats.pack(side="right")

    def _toggle_bg(self) -> None:
        self.app.wave.set_enabled(bool(self.switch.get()))

    def _refresh_stats(self) -> None:
        w = self.app.wave
        self.stats.configure(text=f"FPS фона: {w.fps:.0f}   ·   частиц: {w.count}   ·   режим: {w.mode}")
        self._job = self.after(500, self._refresh_stats)

    def on_show(self) -> None:
        if self._job is None:
            self._refresh_chips()
            self._refresh_stats()

    def on_hide(self) -> None:
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
