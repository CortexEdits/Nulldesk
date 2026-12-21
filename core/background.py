"""Фоновый слой NullDesk: многослойная волна металлических частиц на tk.Canvas.

Что внутри:
  * 5 слоёв частиц (графит -> хром -> шампань) + редкие яркие «искры»;
  * 3 тонкие металлические «жилы» волны (сплайны) - придают эффект жидкого металла;
  * дыхание амплитуды, бегущий блик (specular sweep), параллакс от курсора;
  * отталкивание от курсора со «шлейфом» по скорости мыши и пружинным возвратом;
  * кольцевые волны от клика (ripple).

Оптимизация:
  * вся физика - NumPy (векторно), Tk трогаем только для реально сместившихся частиц;
  * прямые вызовы tk.call вместо обёрток tkinter (в разы быстрее);
  * дальние слои - прямоугольники 1-2 px (рисуются быстрее овалов);
  * не рисуем частицы под основной карточкой и за краями окна;
  * пауза при сворачивании, ~10 FPS без фокуса, авто-регулятор 30 -> 20 -> 15 FPS.
"""
from __future__ import annotations

import math
import time
import tkinter as tk

import numpy as np

TWO_PI = 2.0 * math.pi
BG_RGB = (6, 6, 8)          # #060608
LEVELS = 12                 # ступеней яркости (мерцание хрома)
FPS_LEVELS = (30, 20, 15)   # целевые FPS, регулятор переключает вниз при нагрузке
IDLE_INTERVAL = 0.10        # окно без фокуса: ~10 FPS
BASELINE = 74               # px от нижнего края до центра волны
REPEL_R = 140               # радиус отталкивания курсора, px
REPEL_A = 7600.0            # сила отталкивания
SPRING = 8.5                # возврат в волну
DAMPING = 3.6
MOVE_EPS = 0.35             # не перерисовываем частицу, сдвинувшуюся меньше (px)

RIPPLE_LIFE = 1.7           # c
RIPPLE_SPEED = 440.0        # px/с
RIPPLE_BAND = 38.0          # толщина кольца, px
RIPPLE_FORCE = 2800.0

STRAND_POINTS = 56
STRAND_SPRING = 70.0        # жёсткость пружины жил
STRAND_DAMP = 14.0
# (индекс слоя, цвет жилы) - жилы повторяют поверхность волны трёх ближних слоёв
STRANDS = ((1, "#3C3C46"), (2, "#7C7459"), (3, "#BDAE86"))

# Слои от дальнего (тёмный графит) к ближнему (хром и шампань), последний - искры.
LAYERS = (
    dict(count=130, size=(1.1, 2.1), shape="rect", dep=0.35, yoff=-0.030, amp=0.050, freq=1.00,
         ws=0.55, amp2=0.018, freq2=2.3, ws2=0.80, drift=0.010, spread=0.060, intensity=0.55,
         shim=(0.4, 1.4), palette=(("#2E2E36", .45), ("#4A4B55", .35), ("#7A7058", .20))),
    dict(count=150, size=(1.3, 2.5), shape="rect", dep=0.65, yoff=-0.010, amp=0.046, freq=1.25,
         ws=0.70, amp2=0.016, freq2=2.8, ws2=0.95, drift=0.015, spread=0.050, intensity=0.70,
         shim=(0.4, 1.4), palette=(("#4A4B55", .35), ("#8A8F98", .40), ("#B8A982", .25))),
    dict(count=170, size=(1.6, 3.0), shape="oval", dep=1.00, yoff=0.012, amp=0.042, freq=1.50,
         ws=0.90, amp2=0.014, freq2=3.1, ws2=1.10, drift=0.020, spread=0.042, intensity=0.85,
         shim=(0.4, 1.4), palette=(("#9AA0A8", .35), ("#C9CED6", .35), ("#D8C79E", .30))),
    dict(count=140, size=(1.8, 3.4), shape="oval", dep=1.45, yoff=0.030, amp=0.038, freq=1.80,
         ws=1.15, amp2=0.012, freq2=3.6, ws2=1.30, drift=0.026, spread=0.034, intensity=1.00,
         shim=(0.4, 1.4), palette=(("#C9CED6", .35), ("#D8C79E", .35), ("#F3E8C8", .30))),
    dict(count=26, size=(2.6, 4.0), shape="oval", dep=1.8, yoff=0.020, amp=0.040, freq=1.65,
         ws=1.00, amp2=0.013, freq2=3.3, ws2=1.20, drift=0.032, spread=0.045, intensity=1.00,
         shim=(1.2, 3.0), palette=(("#F3E8C8", .60), ("#E6EAF0", .40))),
)


def _make_ramp(color_hex: str, intensity: float) -> list[str]:
    h = color_hex.lstrip("#")
    rgb = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    ramp = []
    for k in range(LEVELS):
        t = (0.16 + 0.84 * k / (LEVELS - 1)) * intensity
        c = tuple(int(BG_RGB[i] + (rgb[i] - BG_RGB[i]) * t) for i in range(3))
        ramp.append("#%02x%02x%02x" % c)
    return ramp


class ParticleWave:
    def __init__(self, canvas: tk.Canvas, density: float = 1.0, scale: float = 1.0,
                 strands: bool = True, seed: int = 7) -> None:
        self.canvas = canvas
        self.root = canvas.winfo_toplevel()
        self.scale = scale
        self.enabled = True
        self.fps = 0.0
        self.mode = "старт"
        self.t = 0.0

        self.dim_rects: list[tuple] = []     # (x1, y1, x2, y2, макс_ступень)
        self.occluders: list[tuple] = []     # (x1, y1, x2, y2) - закрыто виджетом
        self.strand_x0 = 0.0                 # жилы рисуем правее этой x (левее - меню)
        self.ripples: list[list[float]] = []
        self._pp = None                      # прошлая позиция курсора
        self._pv = [0.0, 0.0]                # сглаженная скорость курсора, px/с
        self._par = [0.0, 0.0]               # сглаженный параллакс -1..1

        # tk.call напрямую: заметно быстрее canvas.coords()/itemconfigure()
        self._tcl = canvas.tk.call
        self._w = str(canvas)

        rng = np.random.default_rng(seed)
        parts: dict[str, list] = {k: [] for k in (
            "bx", "vx", "dy", "r", "ramp_id", "shs", "shp", "amp", "freq", "ws", "dep",
            "ph", "amp2", "freq2", "ws2", "ph2", "yoff", "spread")}
        self.ramps: list[list[str]] = []
        shapes: list[str] = []

        for li, L in enumerate(LAYERS):
            n = max(6, int(L["count"] * density))
            colors, weights = zip(*L["palette"])
            w = np.array(weights, dtype=float)
            pick = rng.choice(len(colors), size=n, p=w / w.sum())
            base = len(self.ramps)
            self.ramps.extend(_make_ramp(c, L["intensity"]) for c in colors)
            shapes.extend([L["shape"]] * n)

            parts["ramp_id"].append(base + pick)
            parts["bx"].append(rng.random(n))
            parts["vx"].append(L["drift"] * rng.uniform(0.8, 1.25, n))
            parts["dy"].append(np.clip(rng.normal(0, 1, n), -2.4, 2.4))
            parts["r"].append(rng.uniform(*L["size"], n) * scale / 2)
            parts["shs"].append(rng.uniform(*L["shim"], n))
            parts["shp"].append(rng.uniform(0, TWO_PI, n))
            for key in ("amp", "freq", "ws", "amp2", "freq2", "ws2", "yoff", "spread", "dep"):
                parts[key].append(np.full(n, L[key]))
            parts["ph"].append(np.full(n, li * 0.9))
            parts["ph2"].append(np.full(n, li * 1.7))

        for key, chunks in parts.items():
            setattr(self, key, np.concatenate(chunks))

        self.count = int(self.bx.size)
        self.ox = np.zeros(self.count)
        self.oy = np.zeros(self.count)
        self.vox = np.zeros(self.count)
        self.voy = np.zeros(self.count)
        self.lvl = np.full(self.count, LEVELS // 2, dtype=np.int16)
        self.hidden = np.zeros(self.count, dtype=bool)
        self.dpx = np.full(self.count, -1e4)     # где частица нарисована сейчас
        self.dpy = np.full(self.count, -1e4)

        # жилы создаём первыми - они лежат под частицами
        self.strands_on = bool(strands)
        self.strand_ids: list[int] = []
        if self.strands_on:
            S, N = len(STRANDS), STRAND_POINTS
            Ls = [LAYERS[li] for li, _ in STRANDS]
            col = lambda key: np.array([[L[key]] for L in Ls])
            self.s_amp, self.s_freq, self.s_ws = col("amp"), col("freq"), col("ws")
            self.s_amp2, self.s_freq2, self.s_ws2 = col("amp2"), col("freq2"), col("ws2")
            self.s_yoff = col("yoff")
            self.s_ph = np.array([[li * 0.9] for li, _ in STRANDS])
            self.s_ph2 = np.array([[li * 1.7] for li, _ in STRANDS])
            self._sg = np.linspace(0.0, 1.0, N)
            self.soy = np.zeros((S, N))
            self.vsoy = np.zeros((S, N))
            width = max(1, int(round(scale)))
            for _, color in STRANDS:
                self.strand_ids.append(canvas.create_line(
                    *([0.0] * (2 * N)), fill=color, width=width, smooth=True,
                    splinesteps=4, capstyle="round", joinstyle="round", tags="fx"))

        mid = LEVELS // 2
        self.ids_list = [
            (canvas.create_rectangle if sh == "rect" else canvas.create_oval)(
                -50, -50, -48, -48, fill=self.ramps[rid][mid], outline="", tags="fx")
            for rid, sh in zip(self.ramp_id.tolist(), shapes)
        ]
        self.ids = np.array(self.ids_list)

        self._job = None
        self._last = time.perf_counter()
        self._level = 0
        self._level_t = self._last
        self._work_avg = 0.0
        self._frames = 0
        self._fps_t = self._last

    # ---------- публичный API ----------
    def set_regions(self, dim: list[tuple], occluders: list[tuple],
                    strand_x0: float = 0.0) -> None:
        self.dim_rects = dim
        self.occluders = occluders
        self.strand_x0 = strand_x0

    def ripple(self, x: float, y: float) -> None:
        """Кольцевая волна от точки клика."""
        if self.enabled:
            self.ripples.append([float(x), float(y), self.t])
            del self.ripples[:-4]

    def start(self) -> None:
        if self._job is None and self.enabled:
            self._last = time.perf_counter()
            self._job = self.canvas.after(16, self._tick)

    def stop(self) -> None:
        if self._job is not None:
            try:
                self.canvas.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None

    def set_enabled(self, flag: bool) -> None:
        self.enabled = bool(flag)
        self.canvas.itemconfigure("fx", state="normal" if flag else "hidden")
        if flag:
            self.start()
        else:
            self.stop()
            self.mode, self.fps = "выключен", 0.0

    # ---------- цикл ----------
    def _tick(self) -> None:
        self._job = None
        if not self.enabled:
            return
        try:
            viewable = bool(self.root.winfo_viewable())
        except tk.TclError:
            return  # окно уже уничтожено
        now = time.perf_counter()
        if not viewable:  # окно свёрнуто - пауза, почти ноль CPU
            self.mode, self.fps, self._last = "пауза (окно свёрнуто)", 0.0, now
            self._job = self.canvas.after(300, self._tick)
            return

        try:
            focused = self.root.focus_displayof() is not None
        except (KeyError, tk.TclError):
            focused = True

        dt = min(now - self._last, 0.1)
        self._last = now
        self._step(dt, focused)
        work = time.perf_counter() - now

        # регулятор нагрузки
        self._work_avg = self._work_avg * 0.9 + work * 0.1
        iv = 1.0 / FPS_LEVELS[self._level]
        if now - self._level_t > 2.0:
            if self._work_avg > 0.6 * iv and self._level < len(FPS_LEVELS) - 1:
                self._level += 1
                self._level_t = now
            elif self._level > 0 and self._work_avg < 0.4 / FPS_LEVELS[self._level - 1]:
                self._level -= 1
                self._level_t = now

        interval = iv if focused else IDLE_INTERVAL
        self.mode = f"{FPS_LEVELS[self._level]} FPS" if focused else "10 FPS (нет фокуса)"

        self._frames += 1
        if now - self._fps_t >= 1.0:
            self.fps = self._frames / (now - self._fps_t)
            self._frames, self._fps_t = 0, now

        delay = max(1, int((interval - work) * 1000))
        self._job = self.canvas.after(delay, self._tick)

    def _pointer(self, W: int, H: int):
        try:
            gx, gy = self.root.winfo_pointerxy()
            x = gx - self.canvas.winfo_rootx()
            y = gy - self.canvas.winfo_rooty()
        except tk.TclError:
            return None
        return (x, y) if -50 <= x <= W + 50 and -50 <= y <= H + 50 else None

    def _step(self, dt: float, focused: bool) -> None:
        cv = self.canvas
        W = max(cv.winfo_width(), 2)
        H = max(cv.winfo_height(), 2)
        s = self.scale
        self.t += dt
        t = self.t
        U = 700.0 * s                      # условная "единица высоты" волны
        m = 30.0 * s                       # запас за краями экрана
        swell = 1.0 + 0.12 * math.sin(0.33 * t)    # медленное «дыхание» амплитуды
        damp = math.exp(-DAMPING * dt)
        R = REPEL_R * s
        R2 = R * R

        # --- курсор: позиция, скорость, параллакс ---
        ptr = self._pointer(W, H) if focused else None
        if ptr is not None:
            if self._pp is not None and dt > 1e-3:
                for i in (0, 1):
                    v = (ptr[i] - self._pp[i]) / dt
                    self._pv[i] += (max(-2500.0, min(2500.0, v)) - self._pv[i]) * 0.35
            self._pp = ptr
            tx = max(-1.0, min(1.0, (ptr[0] / W - 0.5) * 2))
            ty = max(-1.0, min(1.0, (ptr[1] / H - 0.5) * 2))
        else:
            self._pp = None
            self._pv[0] = self._pv[1] = 0.0
            tx = ty = 0.0
        pvx, pvy = self._pv
        boost = 1.0 + min(math.hypot(pvx, pvy) / 1000.0, 1.0)   # быстрее мышь - сильнее толчок
        k = 1.0 - math.exp(-3.0 * dt)
        self._par[0] += (tx - self._par[0]) * k
        self._par[1] += (ty - self._par[1]) * k

        # --- базовое положение в волне (всё движется вправо) ---
        xn = (self.bx + self.vx * t) % 1.0
        wave = swell * (self.amp * np.sin(TWO_PI * self.freq * xn - self.ws * t + self.ph)
                        + self.amp2 * np.sin(TWO_PI * self.freq2 * xn - self.ws2 * t + self.ph2))
        taper = 0.7 + 0.3 * np.cos(TWO_PI * xn - 0.35 * t + self.ph)
        x = xn * (W + 2 * m) - m + self._par[0] * (9.0 * s) * self.dep
        y = ((H - BASELINE * s) + (self.yoff + wave + self.dy * self.spread * taper) * U
             + self._par[1] * (6.0 * s) * self.dep)

        px = x + self.ox
        py = y + self.oy

        # --- отталкивание от курсора + шлейф ---
        if ptr is not None:
            ddx, ddy = px - ptr[0], py - ptr[1]
            d2 = ddx * ddx + ddy * ddy
            near = np.flatnonzero(d2 < R2)
            if near.size:
                d = np.sqrt(d2[near]) + 1e-3
                fall = (1.0 - d / R) ** 2
                f = fall * REPEL_A * s * boost
                self.vox[near] += ddx[near] / d * f * dt + pvx * fall * dt * 3.0
                self.voy[near] += ddy[near] / d * f * dt + pvy * fall * dt * 3.0

        # --- кольца от кликов ---
        if self.ripples:
            self.ripples = [r for r in self.ripples if t - r[2] < RIPPLE_LIFE]
            for rx, ry, t0 in self.ripples:
                age = t - t0
                rad = age * RIPPLE_SPEED * s
                band = RIPPLE_BAND * s
                ddx, ddy = px - rx, py - ry
                d = np.hypot(ddx, ddy) + 1e-3
                wgt = np.exp(-((d - rad) / band) ** 2) * (1.0 - age / RIPPLE_LIFE) ** 2
                f = wgt * RIPPLE_FORCE * s * dt
                self.vox += ddx / d * f
                self.voy += ddy / d * f

        # --- пружина, затухание, интегрирование ---
        self.vox -= SPRING * self.ox * dt
        self.voy -= SPRING * self.oy * dt
        self.vox *= damp
        self.voy *= damp
        self.ox += self.vox * dt
        self.oy += self.voy * dt
        lim = 260.0 * s
        np.clip(self.ox, -lim, lim, out=self.ox)
        np.clip(self.oy, -lim, lim, out=self.oy)
        px = x + self.ox
        py = y + self.oy

        # --- яркость: мерцание + вспышка у смещённых + бегущий блик ---
        shim = (np.sin(self.shs * t + self.shp) * 0.5 + 0.5) * (LEVELS - 4)
        glow = np.minimum(np.hypot(self.ox, self.oy) / (30.0 * s), 2.5)
        sweep = (t * 0.085) % 1.6 - 0.3
        glint = np.exp(-((px / W - sweep) / 0.07) ** 2) * 4.0
        target = (shim + glow + glint).astype(np.int16)
        np.clip(target, 0, LEVELS - 1, out=target)
        for x1, y1, x2, y2, cap in self.dim_rects:
            inside = (px >= x1) & (px <= x2) & (py >= y1) & (py <= y2)
            target[inside] = np.minimum(target[inside], cap)

        # --- что рисовать: не рисуем за пределами окна и под основной карточкой ---
        hide = (px < -30) | (px > W + 30) | (py < -30) | (py > H + 30)
        for x1, y1, x2, y2 in self.occluders:
            hide |= (px >= x1) & (px <= x2) & (py >= y1) & (py <= y2)

        tcl, w = self._tcl, self._w
        newly = hide & ~self.hidden
        if newly.any():
            for item in self.ids[newly].tolist():
                tcl(w, "coords", item, -50, -50, -48, -48)
            self.dpx[newly] = -1e4
        self.hidden = hide

        # перерисовываем только реально сдвинувшиеся
        moved = ~hide & ((np.abs(px - self.dpx) + np.abs(py - self.dpy)) > MOVE_EPS * s)
        idx = np.flatnonzero(moved)
        if idx.size:
            r = self.r[idx]
            xs, ys = px[idx], py[idx]
            for item, a, b, c, d in zip(self.ids[idx].tolist(), (xs - r).tolist(),
                                        (ys - r).tolist(), (xs + r).tolist(),
                                        (ys + r).tolist()):
                tcl(w, "coords", item, a, b, c, d)
            self.dpx[idx] = xs
            self.dpy[idx] = ys

        chg = np.flatnonzero(~hide & (target != self.lvl))
        if chg.size:
            for i, rid, lv in zip(chg.tolist(), self.ramp_id[chg].tolist(),
                                  target[chg].tolist()):
                tcl(w, "itemconfigure", self.ids_list[i], "-fill", self.ramps[rid][lv])
            self.lvl[chg] = target[chg]

        if self.strands_on:
            self._step_strands(W, H, s, t, m, U, swell, dt, damp, R, R2, ptr, pvx, pvy, boost)

    def _step_strands(self, W, H, s, t, m, U, swell, dt, damp, R, R2, ptr, pvx, pvy, boost):
        """Тонкие сплайны-«жилы»: та же волна, но гладкой линией + реакция на курсор."""
        xn0 = min(max((self.strand_x0 + m) / (W + 2 * m), 0.0), 0.95)
        g = xn0 + (1.0 - xn0) * self._sg                     # (N,)
        sx = g * (W + 2 * m) - m
        wave = swell * (self.s_amp * np.sin(TWO_PI * self.s_freq * g - self.s_ws * t + self.s_ph)
                        + self.s_amp2 * np.sin(TWO_PI * self.s_freq2 * g - self.s_ws2 * t + self.s_ph2))
        sy = (H - BASELINE * s) + (self.s_yoff + wave) * U    # (S, N)

        # жила мягко «прогибается» от курсора: пружина тянется к гауссову горбу
        tgt = 0.0
        if ptr is not None:
            ddx = sx - ptr[0]
            ddy = sy - ptr[1]
            gx = np.exp(-(ddx / (0.55 * R)) ** 2)
            gy = np.exp(-(ddy / (0.9 * R)) ** 2)
            dir_y = np.clip(ddy / (0.3 * R), -1.0, 1.0)
            tgt = dir_y * gx * gy * 42.0 * s * min(boost, 1.6)
        self.vsoy += ((tgt - self.soy) * STRAND_SPRING - self.vsoy * STRAND_DAMP) * dt
        self.soy += self.vsoy * dt
        np.clip(self.soy, -60.0 * s, 60.0 * s, out=self.soy)
        sy = sy + self.soy

        flat = np.empty((len(STRANDS), STRAND_POINTS, 2))
        flat[:, :, 0] = sx
        flat[:, :, 1] = sy
        tcl, w = self._tcl, self._w
        for item, row in zip(self.strand_ids, flat):
            tcl(w, "coords", item, *row.ravel().tolist())
