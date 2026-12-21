"""Генерирует assets/icon.ico (буква N цвета шампань на графитовой плитке)."""
from pathlib import Path

from PIL import Image, ImageDraw

SS = 4                      # суперсэмплинг для гладких краёв
SIZE = 256
OUT = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"


def build() -> Image.Image:
    n = SIZE * SS
    k = lambda v: int(v * SS)

    tile = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle((k(8), k(8), k(248), k(248)), radius=k(54),
                        fill=(10, 10, 14, 255), outline=(74, 74, 85, 255), width=k(3))

    mask = Image.new("L", (n, n), 0)
    pts = [(70, 194), (70, 62), (96, 62), (160, 142), (160, 62), (186, 62),
           (186, 194), (160, 194), (96, 114), (96, 194)]
    ImageDraw.Draw(mask).polygon([(k(x), k(y)) for x, y in pts], fill=255)

    grad = Image.new("RGBA", (n, n))
    top, bot = (243, 232, 200), (190, 170, 120)
    gd = ImageDraw.Draw(grad)
    for y in range(n):
        t = y / (n - 1)
        gd.line([(0, y), (n, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)) + (255,))
    tile.paste(grad, (0, 0), mask)
    return tile.resize((SIZE, SIZE), Image.LANCZOS)


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    build().save(OUT, format="ICO",
                 sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("OK:", OUT)
