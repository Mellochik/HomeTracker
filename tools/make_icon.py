r"""Генерация app.ico для десктоп-приложения HomeTracker.

Запуск:  python tools\make_icon.py   (нужен Pillow)
Результат: app.ico в корне проекта (используется в desktop.spec).
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "app.ico"

# Координаты заданы в сетке 64x64 и масштабируются под размер изображения.
BG = (37, 99, 235, 255)  # синий фон
WHITE = (255, 255, 255, 255)


def make_icon(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size / 64

    # Фон — скруглённый квадрат
    d.rounded_rectangle([2 * s, 2 * s, 62 * s, 62 * s], radius=14 * s, fill=BG)
    # Крыша (треугольник)
    d.polygon([(32 * s, 10 * s), (10 * s, 34 * s), (54 * s, 34 * s)], fill=WHITE)
    # Корпус дома
    d.rectangle([16 * s, 34 * s, 48 * s, 56 * s], fill=WHITE)
    # Дверь
    d.rectangle([28 * s, 44 * s, 36 * s, 56 * s], fill=BG)
    return img


def main() -> None:
    base = make_icon(256)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    base.save(OUT, format="ICO", sizes=sizes)
    print(f"Иконка: {OUT} ({OUT.stat().st_size} байт)")


if __name__ == "__main__":
    main()
