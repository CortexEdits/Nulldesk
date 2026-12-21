"""Главное окно NullDesk: Canvas-фон, стеклянное боковое меню, карточка с инструментом."""
from __future__ import annotations

import os
import tkinter as tk
import traceback

import customtkinter as ctk

import config
from core import logger
from core.background import ParticleWave
from tools.registry import TOOL_SPECS, load_tool_class
from ui import theme
from ui.anim import Smoother, Tween, ease_out_cubic, mix
from ui.base_tool import PlaceholderTool
from ui.glass import rounded_points

MARGIN = 16
SIDEBAR_W = 240
HEADER_H = 92
FOOTER_H = 124      # нижняя полоса, где волна видна полностью
NAV_TOP = 106
NAV_STEP = 42
NAV_H = 36
VIEW_PAD = 18       # отступ содержимого внутри карточки


def _spaced(text: str) -> str:
    return " ".join(text)


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__(fg_color=theme.BG)
        try:
            self.s = float(self._get_window_scaling())   # масштаб Windows (100/125/150%)
        except AttributeError:
            self.s = 1.0

        self.title(config.APP_NAME)
        self.geometry(config.WINDOW_DEFAULT)
        self.minsize(*config.WINDOW_MIN)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._specs = {sp.id: sp for sp in TOOL_SPECS}
        self._views: dict[str, ctk.CTkFrame] = {}
        self._current = None
        self._current_id: str | None = None
        self._hover: str | None = None
        self._nav: list[dict] = []
        self._tween: Tween | None = None
        self._sm = Smoother(self, self._on_anim, rate=14.0)

        self.canvas = tk.Canvas(self, bg=theme.BG, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)

        self.wave = ParticleWave(self.canvas, density=config.BG_DENSITY, scale=self.s,
                                 strands=config.BG_STRANDS)

        self._build_sidebar()
        self._build_header()
        self._build_card()
        self.canvas.tag_lower("glass")     # стекло - под частицами
        self.canvas.tag_raise("ui")        # текст и пункты меню - над частицами

        self.canvas.bind("<Configure>", self._layout)
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", self._on_leave)
        self.canvas.bind("<Button-1>", self._on_click)

        self.after(350, self._finish_window)    # иконка и цвет заголовка после CTk
        self.navigate("home")
        self.wave.start()

    # ---------- построение интерфейса ----------
    def _font(self, size: int, weight: str = "normal") -> tuple:
        return (theme.FONT_FAMILY, -int(size * self.s), weight)   # отрицательное = пиксели

    def _build_sidebar(self) -> None:
        c, s = self.canvas, self.s
        x0 = MARGIN * s
        xr = (MARGIN + SIDEBAR_W) * s
        self._sb_poly = c.create_polygon(
            rounded_points(0, 0, 100, 100, 10), smooth=True, fill=theme.GLASS_FILL,
            outline=theme.METAL_LINE, width=1, tags="glass")
        self._sb_hl = c.create_line(0, 0, 0, 0, fill=theme.SPECULAR, width=1, tags="ui")

        # логотип: знак + название
        c.create_polygon(rounded_points(x0 + 18 * s, 24 * s, x0 + 54 * s, 60 * s, 10 * s),
                         smooth=True, fill="#14141A", outline=theme.METAL_LINE_HI,
                         width=1, tags="ui")
        c.create_text(x0 + 36 * s, 42 * s, text="N", font=self._font(18, "bold"),
                      fill=theme.CHAMPAGNE, tags="ui")
        c.create_text(x0 + 66 * s, 37 * s, text="NullDesk", anchor="w",
                      font=self._font(18, "bold"), fill=theme.CHAMPAGNE_LIGHT, tags="ui")
        c.create_text(x0 + 66 * s, 56 * s, text="L I Q U I D   M E T A L", anchor="w",
                      font=self._font(9), fill=theme.CHROME_DIM, tags="ui")
        c.create_line(x0 + 18 * s, 80 * s, xr - 18 * s, 80 * s, fill="#1E1E26",
                      width=1, tags="ui")

        # пункты меню с заголовками секций
        self._bar = c.create_line(-10, -10, -10, -10, fill=theme.CHAMPAGNE, width=max(2, int(3 * s)),
                                  capstyle="round", tags="ui")
        y, last = NAV_TOP, ""
        for spec in TOOL_SPECS:
            if spec.group and spec.group != last:
                y += 12
                c.create_text(x0 + 30 * s, (y + 6) * s, text=_spaced(spec.group), anchor="w",
                              font=self._font(9, "bold"), fill=theme.LABEL_DIM, tags="ui")
                y += 20
                last = spec.group
            y1, y2 = y * s, (y + NAV_H) * s
            x1, x2 = (MARGIN + 12) * s, xr - 12 * s
            cy = (y1 + y2) / 2
            pill = c.create_polygon(rounded_points(x1, y1, x2, y2, theme.RADIUS_SMALL * s),
                                    smooth=True, fill="", outline="", width=1, tags="ui")
            glyph = c.create_text(x1 + 22 * s, cy, text=spec.glyph, font=self._font(14),
                                  fill=theme.CHROME_DIM, tags="ui")
            label = c.create_text(x1 + 44 * s, cy, text=spec.title, anchor="w",
                                  font=self._font(13), fill=theme.TEXT_DIM, tags="ui")
            self._nav.append(dict(id=spec.id, rect=(x1, y1, x2, y2), cy=cy, lx=x1 + 44 * s,
                                  bar_x=x1 + 5 * s, pill=pill, glyph=glyph, label=label))
            y += NAV_STEP
        c.tag_raise(self._bar)          # акцентная полоска поверх пилюль

        self._ver_text = c.create_text(x0 + 24 * s, 0, text=f"v{config.APP_VERSION}",
                                       anchor="w", font=self._font(10),
                                       fill=theme.LABEL_DIM, tags="ui")

    def _build_header(self) -> None:
        c, s = self.canvas, self.s
        self._hdr_x = (MARGIN + SIDEBAR_W + MARGIN) * s + 4 * s
        self._hdr_title = c.create_text(self._hdr_x, (MARGIN + 32) * s, anchor="w",
                                        font=self._font(26, "bold"), fill=theme.BG, tags="ui")
        self._hdr_sub = c.create_text(self._hdr_x, (MARGIN + 60) * s, anchor="w",
                                      font=self._font(12), fill=theme.BG, tags="ui")
        self._hdr_line = c.create_line(self._hdr_x, (MARGIN + 76) * s, self._hdr_x,
                                       (MARGIN + 76) * s, fill=theme.METAL_LINE_HI, width=2,
                                       capstyle="round", tags="ui")

    def _build_card(self) -> None:
        self.card = ctk.CTkFrame(
            self.canvas, fg_color=theme.PANEL, bg_color=theme.BG,
            corner_radius=theme.RADIUS_CARD, border_width=1, border_color=theme.METAL_LINE)
        self._card_win = self.canvas.create_window(0, 0, window=self.card, anchor="nw",
                                                   width=100, height=100)
        # «сцена»: сюда кладутся инструменты, она обрезает выезжающий снизу вид
        self.stage = ctk.CTkFrame(self.card, fg_color="transparent", corner_radius=0)
        self.stage.pack(fill="both", expand=True, padx=VIEW_PAD, pady=VIEW_PAD)

    # ---------- раскладка ----------
    def _layout(self, _event=None) -> None:
        c, s = self.canvas, self.s
        W, H = c.winfo_width(), c.winfo_height()
        if W < 100 or H < 100:
            return
        m = MARGIN * s
        sb = (m, m, (MARGIN + SIDEBAR_W) * s, H - m)
        r = theme.RADIUS_CARD * s
        c.coords(self._sb_poly, *rounded_points(*sb, r))
        c.coords(self._sb_hl, sb[0] + r + 4 * s, sb[1] + 1.5 * s, sb[2] - r - 4 * s, sb[1] + 1.5 * s)
        c.coords(self._ver_text, sb[0] + 24 * s, sb[3] - 24 * s)

        cx1, cy1 = sb[2] + m, (MARGIN + HEADER_H) * s
        cx2, cy2 = W - m, H - FOOTER_H * s
        c.coords(self._card_win, cx1, cy1)
        c.itemconfigure(self._card_win, width=max(int(cx2 - cx1), 50),
                        height=max(int(cy2 - cy1), 50))

        inset = 3 * s
        self.wave.set_regions(
            dim=[(*sb, 4)],   # под меню частицы приглушены (читаемость текста)
            occluders=[(cx1 + inset, cy1 + inset, cx2 - inset, cy2 - inset)],
            strand_x0=sb[2] + 6 * s)

    # ---------- анимации интерфейса ----------
    def _on_anim(self, changed: list) -> None:
        if any(k[0] in "ah" or k == "bar" for k in changed):
            self._style_nav()
        if "hdr" in changed:
            self._style_header()

    def _style_nav(self) -> None:
        c, s, sm = self.canvas, self.s, self._sm
        for n in self._nav:
            a, h = sm.get("a:" + n["id"]), sm.get("h:" + n["id"])
            glow = max(a, h * 0.55)
            if glow > 0.02:
                fill = mix(theme.GLASS_FILL, theme.NAV_ACTIVE_FILL, min(glow * 1.2, 1.0))
                outline = mix(mix(theme.GLASS_FILL, theme.METAL_LINE, h), theme.METAL_LINE_HI, a)
            else:
                fill = outline = ""
            c.itemconfigure(n["pill"], fill=fill, outline=outline)
            c.itemconfigure(n["label"], fill=mix(mix(theme.TEXT_DIM, theme.TEXT, h),
                                                 theme.CHAMPAGNE_LIGHT, a))
            c.itemconfigure(n["glyph"], fill=mix(mix(theme.CHROME_DIM, theme.CHROME, h),
                                                 theme.CHAMPAGNE, a))
            c.coords(n["label"], n["lx"] + 3 * s * h, n["cy"])
        active = next((n for n in self._nav if n["id"] == self._current_id), None)
        if active:
            by, bx = sm.get("bar"), active["bar_x"]
            c.coords(self._bar, bx, by - 9 * s, bx, by + 9 * s)

    def _style_header(self) -> None:
        c, s = self.canvas, self.s
        h = self._sm.get("hdr")
        off = (1.0 - h) * 22 * s
        h2 = max(0.0, (h - 0.25) / 0.75)
        c.coords(self._hdr_title, self._hdr_x + off, (MARGIN + 32) * s)
        c.itemconfigure(self._hdr_title, fill=mix(theme.BG, theme.CHAMPAGNE_LIGHT, h))
        c.coords(self._hdr_sub, self._hdr_x + off * 0.6, (MARGIN + 60) * s)
        c.itemconfigure(self._hdr_sub, fill=mix(theme.BG, theme.CHROME_DIM, h2))
        y = (MARGIN + 76) * s
        c.coords(self._hdr_line, self._hdr_x, y, self._hdr_x + 40 * s * h2, y)

    # ---------- меню ----------
    def _hit(self, x: float, y: float) -> str | None:
        for n in self._nav:
            x1, y1, x2, y2 = n["rect"]
            if x1 <= x <= x2 and y1 <= y <= y2:
                return n["id"]
        return None

    def _on_motion(self, e) -> None:
        hid = self._hit(e.x, e.y)
        if hid != self._hover:
            self._hover = hid
            self.canvas.configure(cursor="hand2" if hid else "")
            for n in self._nav:
                self._sm.set("h:" + n["id"], 1.0 if n["id"] == hid else 0.0, rate=18.0)

    def _on_leave(self, _e) -> None:
        if self._hover is not None:
            self._hover = None
            self.canvas.configure(cursor="")
            for n in self._nav:
                self._sm.set("h:" + n["id"], 0.0, rate=18.0)

    def _on_click(self, e) -> None:
        hid = self._hit(e.x, e.y)
        if hid:
            self.navigate(hid)
        else:
            self.wave.ripple(e.x, e.y)      # кольцо волны от клика по фону

    # ---------- навигация ----------
    def navigate(self, tool_id: str) -> None:
        if tool_id == self._current_id or tool_id not in self._specs:
            return
        spec = self._specs[tool_id]
        view = self._views.get(tool_id) or self._make_view(spec)
        first = self._current is None
        if self._tween:
            self._tween.cancel()
        if self._current is not None:
            self._current.on_hide()
            self._current.place_forget()
        self._current, self._current_id = view, tool_id

        # плавное появление: вид «выезжает» снизу
        off = int(16 * self.s)
        view.place(x=0, y=off, relwidth=1, relheight=1)
        view.on_show()
        self._tween = Tween(self, 260, lambda e: view.place_configure(
            y=int((1.0 - e) * off)), ease_out_cubic)

        # заголовок и меню
        self.canvas.itemconfigure(self._hdr_title, text=spec.title)
        self.canvas.itemconfigure(self._hdr_sub, text=spec.subtitle)
        self._sm.snap("hdr", 0.0)
        self._sm.set("hdr", 1.0, rate=8.0)
        self._style_header()
        for n in self._nav:
            self._sm.set("a:" + n["id"], 1.0 if n["id"] == tool_id else 0.0, rate=12.0)
            if n["id"] == tool_id:
                if first:
                    self._sm.snap("bar", n["cy"])
                self._sm.set("bar", n["cy"], rate=13.0)
        self._style_nav()

    def _make_view(self, spec):
        try:
            cls = load_tool_class(spec)
            view = cls(self.stage, self) if cls else PlaceholderTool(self.stage, self, spec)
        except Exception:
            err = traceback.format_exc()
            logger.log_current(f"Не загрузился модуль {spec.id}")
            view = PlaceholderTool(self.stage, self, spec, note=err)
        self._views[spec.id] = view
        return view

    # ---------- служебное ----------
    def report_callback_exception(self, exc, val, tb) -> None:
        """Ошибки в обработчиках Tk пишем в error.log, а не в пустую консоль."""
        logger.log_exception(exc, val, tb)

    def _finish_window(self) -> None:
        ico = config.resource_path("assets/icon.ico")
        if ico.exists():
            try:
                self.iconbitmap(str(ico))
            except tk.TclError:
                pass
        self._style_titlebar()

    def _style_titlebar(self) -> None:
        """Windows 11: заголовок и рамка окна в цвет приложения. На Windows 10 молча пропускается."""
        if os.name != "nt":
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute

            def put(attr: int, value: int) -> None:
                v = ctypes.c_int(value)
                dwm(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v))

            put(20, 1)            # тёмный режим заголовка
            put(35, 0x080606)     # цвет заголовка  = #060608  (COLORREF 0x00BBGGRR)
            put(34, 0x554A4A)     # цвет рамки      = #4A4A55
            put(36, 0x9EC7D8)     # цвет текста     = #D8C79E
        except Exception:
            pass

    def _on_close(self) -> None:
        self.wave.stop()
        for view in self._views.values():
            try:
                view.on_close()
            except Exception:
                logger.log_current("Ошибка при сохранении данных")
        self.destroy()
