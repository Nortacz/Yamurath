"""Spolecne kresleni pro make_title.py a make_ui.py: stetec, zlato, okvetni listky, reliefni kov."""
import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

FONTS = "C:/Windows/Fonts/"


def noise(size, cell, low=0, high=255):
    small = Image.new("L", (size[0] // cell + 2, size[1] // cell + 2))
    small.putdata([random.randint(low, high) for _ in range(small.width * small.height)])
    return small.resize((small.width * cell, small.height * cell), Image.BICUBIC).crop((0, 0, *size))


def rough(mask, cell, strength):
    """Okraj jako od stetce"""
    soft = mask.filter(ImageFilter.GaussianBlur(strength))
    edge = ImageChops.add(soft, noise(mask.size, cell), 1, -128).point(lambda v: max(0, min(255, (v - 96) * 5)))
    return ImageChops.multiply(edge, soft.point(lambda v: min(255, v * 6)))


def paint(base, mask, fill):
    layer = fill if isinstance(fill, Image.Image) else Image.new("RGBA", base.size, fill)
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
    base.alpha_composite(layer)


def petal(base, x, y, size, turn, color):
    s = Image.new("RGBA", (size * 8, size * 8))
    d = ImageDraw.Draw(s)
    c = size * 4
    d.polygon([(c + size * 2.5 * math.sin(t) * (0.62 - 0.38 * math.cos(t - math.pi)), c - size * 3.4 * math.cos(t) + (size * 1.1 if abs(t) < 0.1 else 0)) for t in [k * math.pi / 30 - math.pi for k in range(61)]], fill=color)
    s = s.rotate(turn, Image.BICUBIC).resize((size * 2, size * 2), Image.LANCZOS)
    base.alpha_composite(s, (int(x - size), int(y - size)))


def gold(size):
    ramp = Image.new("RGBA", (1, 100))
    stops = [(0, (255, 244, 205)), (38, (247, 205, 112)), (52, (188, 118, 38)), (66, (240, 190, 96)), (99, (150, 84, 22))]
    for y in range(100):
        a, b = next((stops[i], stops[i + 1]) for i in range(len(stops) - 1) if stops[i][0] <= y <= stops[i + 1][0])
        k = (y - a[0]) / (b[0] - a[0])
        ramp.putpixel((0, y), (*(round(p + (q - p) * k) for p, q in zip(a[1], b[1])), 255))
    return ramp.resize(size, Image.BICUBIC)


GOLD = [(0.0, (46, 22, 7)), (0.32, (122, 70, 20)), (0.55, (204, 146, 58)), (0.75, (246, 206, 118)), (1.0, (255, 250, 222))]
JADE = [(0.0, (4, 26, 22)), (0.4, (18, 84, 66)), (0.7, (86, 176, 138)), (1.0, (228, 255, 240))]


def emboss(base, mask, depth=3.0, height=5.0, ramp=GOLD, shadow=0.75):
    """Z masky udela vypouklou kovovou ozdobu se svetlem zleva shora a stinem pod ni"""
    if shadow:
        paint(base, ImageChops.offset(mask, 0, round(depth)).filter(ImageFilter.GaussianBlur(depth * 1.3)).point(lambda v: int(v * shadow)), (0, 0, 0, 255))
    h = np.asarray(mask.filter(ImageFilter.GaussianBlur(depth)), "f") / 255 * height * depth
    gy, gx = np.gradient(h)
    light = (-gx * -0.45 - gy * -0.75 + 0.55) / np.sqrt(gx ** 2 + gy ** 2 + 1)
    level = np.clip(light * 0.95 + (np.asarray(noise(mask.size, 3), "f") / 255 - 0.5) * 0.10, 0, 1)
    rgb = np.stack([np.interp(level, [p for p, _ in ramp], [c[i] for _, c in ramp]) for i in range(3)], -1)
    layer = Image.fromarray(np.dstack([rgb, np.full(mask.size[::-1], 255.0)]).astype("uint8"), "RGBA")
    paint(base, mask, layer)


def mask_of(size, draw):
    """Vyhlazena maska: nakresli se ve ctyrnasobku a zmensi"""
    big = Image.new("L", (size[0] * 4, size[1] * 4))
    draw(ImageDraw.Draw(big), 4)
    return big.resize(size, Image.LANCZOS)


def flower(base, x, y, r, turn=0.0, color=(250, 178, 200)):
    """Kvet sakury z peti listku se zarezem"""
    n = int(r * 2.6)
    def shape(d, k):
        for i in range(5):
            a = turn + i * 2 * math.pi / 5
            pts = []
            for t in range(41):
                b = (t / 40 - 0.5) * 1.18
                q = r * (1 - 0.20 * math.exp(-(b * 9) ** 2)) * (1 - (abs(b) / 0.62) ** 3.2 * 0.72)
                pts.append(((n / 2 + q * math.sin(a + b)) * k, (n / 2 - q * math.cos(a + b)) * k))
            d.polygon([(n / 2 * k, n / 2 * k), *pts], fill=255)
    m = mask_of((n, n), shape)
    at = (int(x - n / 2), int(y - n / 2))
    tile = Image.new("RGBA", (n, n))
    paint(tile, ImageChops.offset(m, 0, 2).filter(ImageFilter.GaussianBlur(3)), (30, 6, 10, 190))
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.clip(np.hypot(xx - n / 2, yy - n / 2) / r, 0, 1)[..., None]
    rgb = np.array((214, 70, 112)) * (1 - d) + np.array(color) * d
    rays = 1 + 0.06 * np.sin(np.arctan2(xx - n / 2, yy - n / 2) * 35)[..., None]
    paint(tile, m, Image.fromarray(np.dstack([np.clip(rgb * rays, 0, 255), np.full((n, n), 255.0)]).astype("uint8"), "RGBA"))
    dots = mask_of((n, n), lambda d, k: [d.ellipse([(n / 2 + r * q * math.cos(a) - r * 0.045) * k, (n / 2 + r * q * math.sin(a) - r * 0.045) * k, (n / 2 + r * q * math.cos(a) + r * 0.045) * k, (n / 2 + r * q * math.sin(a) + r * 0.045) * k], fill=255) for a, q in [(turn + i * 0.785, 0.2 + 0.12 * (i % 2)) for i in range(8)]])
    paint(tile, dots, (255, 226, 130, 255))
    layer = Image.new("RGBA", base.size)
    layer.paste(tile, at)
    base.alpha_composite(layer)
