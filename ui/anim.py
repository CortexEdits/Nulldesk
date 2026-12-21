"""Лёгкие анимации для Tk: цвета, плавные значения и твины без сторонних библиотек."""
from __future__ import annotations

import math
import time
import tkinter as tk
from typing import Callable


def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(c1: str, c2: str, t: float) -> str:
    """Смешивание двух #rrggbb цветов, t = 0..1."""
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    a, b = _rgb(c1), _rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t + 0.5) for i in range(3))


def ease_out_cubic(p: float) -> float:
    return 1.0 - (1.0 - p) ** 3


def ease_in_out(p: float) -> float:
    return 3 * p * p - 2 * p ** 3


class Smoother:
    """Набор плавных значений: каждое экспоненциально тянется к своей цели.

    Цикл работает только пока есть что анимировать (в покое нагрузки нет).
    on_update(список_изменённых_ключей) вызывается на каждом кадре.
    """

    def __init__(self, widget, on_update: Callable[[list], None], rate: float = 14.0) -> None:
        self.w = widget
        self.cb = on_update
        self.rate = rate
        self._v: dict[str, float] = {}
        self._t: dict[str, float] = {}
        self._r: dict[str, float] = {}
        self._job = None
        self._last = 0.0

    def get(self, key: str, default: float = 0.0) -> float:
        return self._v.get(key, default)

    def snap(self, key: str, value: float) -> None:
        self._v[key] = self._t[key] = value

    def set(self, key: str, target: float, rate: float | None = None) -> None:
        self._v.setdefault(key, 0.0)
        if self._t.get(key) == target and rate is None and self._v[key] == target:
            return
        self._t[key] = target
        self._r[key] = rate or self.rate
        if self._job is None:
            self._last = time.perf_counter()
            try:
                self._job = self.w.after(1, self._tick)
            except tk.TclError:
                pass

    def _tick(self) -> None:
        self._job = None
        now = time.perf_counter()
        dt = min(now - self._last, 0.05)
        self._last = now
        changed, active = [], False
        for k, tgt in self._t.items():
            v = self._v[k]
            if v == tgt:
                continue
            v += (tgt - v) * (1.0 - math.exp(-self._r.get(k, self.rate) * dt))
            if abs(tgt - v) < 0.01:
                v = tgt
            self._v[k] = v
            changed.append(k)
            if v != tgt:
                active = True
        try:
            if changed:
                self.cb(changed)
            if active:
                self._job = self.w.after(16, self._tick)
        except tk.TclError:
            self._job = None


class Tween:
    """Разовая анимация: fn(eased_p) вызывается ~60 раз/с в течение ms миллисекунд."""

    def __init__(self, widget, ms: int, fn: Callable[[float], None],
                 ease: Callable[[float], float] = ease_out_cubic,
                 on_done: Callable[[], None] | None = None) -> None:
        self.w, self.ms, self.fn, self.ease, self.on_done = widget, ms, fn, ease, on_done
        self._t0 = time.perf_counter()
        self._job = None
        self._alive = True
        self._step()

    def _step(self) -> None:
        if not self._alive:
            return
        p = min((time.perf_counter() - self._t0) * 1000.0 / self.ms, 1.0)
        try:
            self.fn(self.ease(p))
            if p < 1.0:
                self._job = self.w.after(16, self._step)
                return
        except tk.TclError:
            pass
        self._alive = False
        if self.on_done:
            self.on_done()

    def cancel(self) -> None:
        self._alive = False
        if self._job is not None:
            try:
                self.w.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
