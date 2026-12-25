"""Nakresli jednoduchou mapu sveta na stary papir z tvaru krajiny v make_world.py. Sever (smer cesty od vesnice) je nahore.
python make_map.py nakresli ceskou mapu Mapa.png, python make_map.py en anglickou MapaEn.png; do hry je nahraje make_hud.py. Bod sveta (x, y) v metrech lezi na obrazku v ((384 - x) / 768, (384 - y) / 768)."""
import math
import os
import random
import sys
from unittest.mock import MagicMock

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from preklady import EN
from kresba import FONTS, emboss, flower, mask_of, noise as speck, paint, rough

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "Zdroje", "Prevedeno", "Panel")
# z make_world.py staci cast do modelu: tvar krajiny, cesty a mista; Unreal k tomu neni potreba
sys.modules["unreal"] = MagicMock()
w = {"__file__": os.path.join(HERE, "make_world.py")}
exec(open(w["__file__"], encoding="utf-8").read().split("# --- modely")[0], w)
random.seed(3)

P, HALF = 2048, w["HALF"]
ENGLISH = "en" in sys.argv[1:]
K = P / (2 * HALF)
INK = (62, 38, 22)


def at(x, y):
    return (HALF - x) * K, (HALF - y) * K


def field(f, n=385):
    """Hodnoty funkce po cele mape, osy uz otocene na obrazek"""
    step = 2 * HALF / (n - 1)
    a = np.array([[f(HALF - i * step, HALF - j * step) for i in range(n)] for j in range(n)], "f")
    return np.asarray(Image.fromarray(a).resize((P, P), Image.BICUBIC))


h = np.asarray(Image.fromarray(np.array(w["grid"], "f")[::-1, ::-1].copy()).resize((P, P), Image.BICUBIC))
wood = field(lambda x, y: w["noise"](x, y, 48, 9), 129)
path = field(lambda x, y: min(w["on_path"](x, y), 30.0))
gy, gx = np.gradient(h, 1 / K)
steep = np.clip((np.hypot(gx, gy) - 0.35) / 0.6, 0, 1)
light = np.clip(0.5 + (gx * 0.5 + gy * 0.8) * 0.55, 0, 1)

paper = np.array((226, 204, 160), "f") * np.ones((P, P, 1), "f")
grain = (np.asarray(speck((P, P), 3), "f") * 0.35 + np.asarray(speck((P, P), 90), "f") * 0.65)[..., None] / 255
paper *= 0.9 + 0.16 * grain
green, rock = np.array((150, 164, 108), "f"), np.array((140, 118, 92), "f")
k = np.clip((wood - 0.42) / 0.2, 0, 1)[..., None] * 0.62 * (1 - steep[..., None])
img = paper * (1 - k) + green * k
k = steep[..., None] * 0.75
img = img * (1 - k) + rock * k
img *= (0.72 + 0.5 * light)[..., None]
# vrstevnice tuskou
line = np.abs(((h + 60) / 4.5) % 1 - 0.5) * 4.5 / np.maximum(np.hypot(gx, gy), 0.05) * K
line = np.clip(1.6 - (2.25 / np.maximum(np.hypot(gx, gy), 0.05) * K - line), 0, 1)[..., None] * 0.22
img = img * (1 - line) + np.array(INK, "f") * line
edge = np.clip(1 - np.abs(path - 2.9) / 0.7, 0, 1)[..., None] * 0.55
road = np.clip((3.1 - path) / 0.6, 0, 1)[..., None]
img = img * (1 - road) + np.array((240, 222, 178), "f") * road
img = img * (1 - edge) + np.array(INK, "f") * edge
# voda a lava podle prohlubni v terenu, spaleniste kolem lavy
near = lambda spot, r: np.clip((r - np.hypot(HALF - np.arange(P)[None, :] / K - spot[0], HALF - np.arange(P)[:, None] / K - spot[1])) / 10, 0, 1)[..., None]
burnt = near(w["LAVA"], 66) * (0.35 + 0.4 * grain)
img = img * (1 - burnt) + np.array((70, 44, 34), "f") * burnt
hot = near(w["LAVA"], 60)
wet = np.maximum(np.maximum(near(w["LAKE"], 40), near(w["SWAMP"], 66)), near((w["FALL"][0] + 33, w["FALL"][1] - 4), 41))
sunk = np.clip((-0.2 - h) / 0.14, 0, 1)[..., None] * np.maximum(wet, hot)
bank = np.clip(1 - np.abs(h + 0.2) / 0.16, 0, 1)[..., None] * 0.6 * np.maximum(wet * (1 - near(w["SWAMP"], 66)), near(w["LAVA"], 60))
img = img * (1 - sunk) + (np.array((96, 142, 160), "f") * (1 - hot) + np.array((240, 112, 30), "f") * hot) * sunk
img = img * (1 - bank) + np.array(INK, "f") * bank
img = Image.fromarray(np.dstack([np.clip(img, 0, 255), np.full((P, P), 255.0)]).astype("uint8"), "RGBA")

# les jako male tusove koruny
trees = Image.new("RGBA", (P, P))
d = ImageDraw.Draw(trees)
spots = []
empty = ((w["CASTLE"], 45), (w["CAMP"], 44), (w["LAVA"], 72), (w["GORGE"], 46), (w["LAKE"], 34), (w["TEMPLE"], 26), (w["GRAVES"], 38), (w["HAMLET"], 24), (w["GROVE"], 38))
for _ in range(16000):
    x, y = random.uniform(-HALF + 12, HALF - 12), random.uniform(-HALF + 12, HALF - 12)
    if w["noise"](x, y, 48, 9) + random.uniform(-0.05, 0.05) > 0.53 and w["on_path"](x, y) > 9 and not w["built"](x, y, 6) and w["ground"](x, y) > -0.1 and all(math.dist((x, y), q) > d for q, d in empty) and all(abs(x - p[0]) + abs(y - p[1]) > 10 for p in spots[-500:]):
        spots.append((x, y))
for x, y in sorted(spots, key=lambda p: -p[1]):
    u, v = at(x, y)
    r = random.uniform(8, 12)
    d.ellipse((u - r * 0.8, v + r * 0.4, u + r * 1.2, v + r * 1.1), fill=(50, 36, 20, 60))
    d.ellipse((u - r, v - r, u + r, v + r), fill=(104, 124, 74, 255), outline=(52, 56, 30, 255), width=2)
    d.arc((u - r * 0.55, v - r * 0.6, u + r * 0.4, v + r * 0.4), 170, 290, fill=(168, 184, 122, 255), width=3)
for x, y in [(w["START"][0] + 42 * math.cos(a), w["START"][1] + 34 * math.sin(a)) for a in (0.4, 0.9, 1.9, 2.5, 3.6, 5.9)] + [(w["path_x"](y) + s, y) for y, s in ((-120, 14), (-92, -13), (-60, 15), (-20, -14), (18, 13), (56, -13), (92, 14))]:
    if not w["built"](x, y, 2):
        u, v = at(x, y)
        d.ellipse((u - 11, v - 11, u + 11, v + 11), fill=(232, 158, 178, 255), outline=(120, 58, 70, 255), width=2)
        d.ellipse((u - 5, v - 7, u + 2, v + 0), fill=(250, 206, 216, 255))
img.alpha_composite(trees)
d = ImageDraw.Draw(img)

u, v = at(*w["POND"])
d.ellipse((u - 18, v - 16, u + 18, v + 16), fill=(96, 142, 160, 255), outline=(*INK, 255), width=3)
for q in (8, 13):
    d.arc((u - q, v - q * 0.7, u + q, v + q * 0.7), 200, 330, fill=(190, 216, 220, 255), width=2)


def roof(x, y, rx, ry, color, tiers=1):
    """Stavba z boku: strechy s prohnutymi rohy nad sebou"""
    u, v = at(x, y)
    for i in range(tiers):
        q, top = 1 - 0.14 * i, v - i * ry * 0.95
        d.rectangle((u - rx * 0.62 * q, top - ry * 0.1, u + rx * 0.62 * q, top + ry * 0.55), fill=(236, 220, 186, 255), outline=(*INK, 255), width=3)
        d.polygon([(u - rx * q * 1.12, top - ry * 0.02), (u - rx * q * 0.6, top - ry * 0.34), (u - rx * q * 0.34, top - ry * 0.85), (u + rx * q * 0.34, top - ry * 0.85), (u + rx * q * 0.6, top - ry * 0.34), (u + rx * q * 1.12, top - ry * 0.02), (u + rx * q * 0.7, top + ry * 0.08), (u - rx * q * 0.7, top + ry * 0.08)], fill=color, outline=(*INK, 255), width=3)


def gate(x, y, r):
    u, v = at(x, y)
    for width, c in ((9, (*INK, 255)), (5, (186, 44, 26, 255))):
        d.line((u - r, v - r * 0.62, u + r, v - r * 0.62), fill=c, width=width + 2)
        d.line((u - r * 0.72, v - r * 0.22, u + r * 0.72, v - r * 0.22), fill=c, width=width - 1)
        for s in (-0.58, 0.58):
            d.line((u + r * s, v - r * 0.6, u + r * s, v + r * 0.75), fill=c, width=width)


RED, DARK = (178, 48, 30, 255), (74, 76, 88, 255)
for k in (0, 2, 5, 8):
    gate(w["path_x"](-184 + (0 if k == 0 else 7 + 4.3 * k)), -184 + (0 if k == 0 else 7 + 4.3 * k), 13 if k == 0 else 9)
for x, y in w["HOMES"]:
    roof(x, y, 18, 16, DARK)
roof(*w["INN"], 22, 20, DARK, 2)
roof(*w["FORGE"], 16, 14, DARK)
roof(*w["SHRINE"], 23, 20, RED)
roof(*w["PAGODA"], 22, 18, RED, 4)
roof(w["CASTLE"][0], w["CASTLE"][1], 44, 34, DARK, 3)
for x, y in w["COTTAGES"]:
    roof(x, y, 18, 16, DARK)
roof(*w["TAVERN"], 22, 20, DARK, 2)
for y in range(196, 300, 17):
    gate(-61, y, 10)
roof(*w["TEMPLE"], 34, 28, RED, 2)
# bambusovy les: stebla s kolinky a uprostred zvonicka
for k in range(46):
    a, r = k * 2.4, 13 + 3.0 * math.sqrt(k)
    u, v = at(w["GROVE"][0] + r * math.cos(a), w["GROVE"][1] + r * math.sin(a))
    if w["on_path"](w["GROVE"][0] + r * math.cos(a), w["GROVE"][1] + r * math.sin(a)) > 3:
        d.line((u, v + 14, u + 3, v - 16), fill=(58, 92, 40, 255), width=5)
        d.line((u, v + 14, u + 3, v - 16), fill=(132, 168, 84, 255), width=2)
        for s in (-1, 1):
            d.line((u + 2, v - 10, u + 2 + s * 10, v - 4), fill=(86, 122, 54, 255), width=3)
roof(*w["GROVE"], 17, 15, RED)
for k in range(16):
    # mece padlych zabodnute v zemi
    a = random.uniform(0, 2 * math.pi)
    u, v = at(w["GRAVES"][0] + 24 * math.cos(a) * random.random() ** 0.5, w["GRAVES"][1] + 20 * math.sin(a) * random.random() ** 0.5)
    d.line((u, v + 13, u + 3, v - 15), fill=(*INK, 255), width=4)
    d.line((u - 5, v - 8, u + 10, v - 6), fill=(*INK, 255), width=4)
u, v = at(*w["CAMP"])
for i in range(22):
    a = i * 2 * math.pi / 22
    if abs((a - 0.5 * math.pi + math.pi) % (2 * math.pi) - math.pi) > 0.3:
        x, y = u + 88 * math.cos(a), v + 88 * math.sin(a)
        d.rectangle((x - 9, y - 8, x + 9, y + 8), fill=(128, 112, 94, 255), outline=(*INK, 255), width=3)
for a in (0.5, 1.9, 3.6, 5.1):
    x, y = u + 50 * math.cos(a), v + 44 * math.sin(a)
    d.polygon([(x, y - 21), (x - 19, y + 13), (x + 19, y + 13)], fill=(150, 88, 58, 255), outline=(*INK, 255), width=3)
d.polygon([(u, v - 22), (u - 12, v + 9), (u + 12, v + 9)], fill=(236, 128, 36, 255), outline=(120, 30, 10, 255), width=3)


def kanji(text, u, v, size, color, down=True):
    """Znaky stetcem, pod sebou"""
    font = ImageFont.truetype(FONTS + "YuGothB.ttc", size)
    m = Image.new("L", (P, P))
    for i, c in enumerate(text):
        ImageDraw.Draw(m).text((u + (0 if down else i * size * 1.05), v + (i * size * 1.05 if down else 0)), c, font=font, fill=255, anchor="mm")
    paint(img, rough(m, 4, 1.2), color)


def seal(text, u, v, size):
    """Cervena pecet se svetlymi znaky"""
    n = len(text)
    m = mask_of((P, P), lambda d, k: d.rounded_rectangle([q * k for q in (u - size * 0.72, v - size * 0.72, u + size * 0.72, v + size * (n - 1) * 1.05 + size * 0.72)], size * 0.16 * k, fill=255))
    paint(img, rough(m, 6, 2.5), (170, 28, 18, 235))
    kanji(text, u, v, size, (246, 224, 184, 255))


def label(text, x, y, size, dy, sign=""):
    u, v = at(x, y)
    text = EN[text] if ENGLISH else text
    if sign:
        seal(sign, u - ImageFont.truetype(FONTS + "palab.ttf", size).getlength(text) / 2 - size * 0.85, v + dy, round(size * 0.72))
    font = ImageFont.truetype(FONTS + "palab.ttf", size)
    for r, a in ((9, 200), (4, 230)):
        m = Image.new("L", (P, P))
        ImageDraw.Draw(m).text((u, v + dy), text, font=font, fill=255, anchor="mm", stroke_width=r)
        paint(img, m.filter(ImageFilter.GaussianBlur(r)), (236, 216, 172, a))
    ImageDraw.Draw(img).text((u, v + dy), text, font=font, fill=(74, 22, 12, 255), anchor="mm")


for text, spot, size, dy, sign in (("Vesnice", (0, -200), 44, 92, "村"), ("Pagoda", w["PAGODA"], 32, 34, "塔"), ("Hrad", w["CASTLE"], 46, 58, "城"), ("Skřetí tábor", w["CAMP"], 44, 122, "鬼"),
                                   ("Rybářská osada", w["HAMLET"], 38, 112, "湖"), ("Bažina", w["SWAMP"], 44, 0, "沼"), ("Bambusový les", (w["GROVE"][0] + 30, w["GROVE"][1]), 36, 78, "竹"), ("Údolí padlých", w["GRAVES"], 40, 92, "墓"),
                                   ("Soutěska", w["GORGE"], 44, 0, "岩"), ("Spálená země", w["LAVA"], 42, 118, "炎"), ("Chrám tisíce bran", w["TEMPLE"], 38, -78, "神")):
    label(text, *spot, size, dy, sign)

# ruka stareho mistra: more vln v rozich, zlate mraky, ruzice a pecet
yy, xx = np.mgrid[0:P, 0:P]
step, wave = 46, np.zeros((P, P), "f")
for row in range(int(P / step * 2) + 3, -1, -1):
    y = row * step * 0.5
    y0, y1 = max(0, int(y - step)), min(P, int(y + step))
    if y0 >= y1:
        continue
    cx = np.round((xx[y0:y1] / step - row % 2) / 2) * 2 + row % 2
    q = np.hypot(xx[y0:y1] - cx * step, yy[y0:y1] - y) / step
    line = np.maximum.reduce([np.exp(-((q - t) * step / 2.4) ** 2) for t in (0.96, 0.66, 0.36)])
    wave[y0:y1] = np.where(q < 1, line, wave[y0:y1])
corner = np.minimum.reduce([np.hypot(xx - a, yy - b) for a in (0, P) for b in (0, P)])
corner = np.clip((250 + 60 * np.sin(np.arctan2(yy - P / 2, xx - P / 2) * 26) - corner) / 90, 0, 1)
paint(img, Image.fromarray((corner * 150).astype("uint8")), (70, 104, 118, 255))
paint(img, Image.fromarray((wave * corner * 235).astype("uint8")), (232, 226, 196, 255))


def cloud(u, v, r, flip):
    """Zlaty mrak z obloucku s rovnou spodni hranou"""
    parts = ((0, 0, 1.0), (1.35, 0.25, 0.75), (-1.3, 0.3, 0.68), (2.5, 0.5, 0.5), (-2.35, 0.55, 0.45))
    def draw(d, k):
        for x, y, q in parts:
            d.ellipse([a * k for a in (u + flip * x * r - q * r, v + y * r - q * r, u + flip * x * r + q * r, v + y * r + q * r)], fill=255)
        d.rounded_rectangle([a * k for a in (u - 3.3 * r, v + 0.45 * r, u + 3.6 * r, v + 1.0 * r)], 0.27 * r * k, fill=255)
    m = mask_of((P, P), draw)
    emboss(img, m, 5, 1.6, [(0, (150, 104, 44)), (0.45, (222, 178, 92)), (0.75, (244, 214, 140)), (1, (255, 244, 206))], 0.5)
    curls = mask_of((P, P), lambda d, k: [d.arc([a * k for a in (u + flip * x * r - q * r * t, v + y * r - q * r * t, u + flip * x * r + q * r * t, v + y * r + q * r * t)], 150, 400, fill=255, width=5 * k) for x, y, q in parts[:3] for t in (0.72, 0.42)])
    paint(img, curls, (140, 88, 30, 220))


for c in ((770, 130, 50, 1), (1690, 160, 58, -1), (175, 1330, 42, 1), (1880, 1360, 36, -1)):
    cloud(*c)

U, V = 1570, 1200
for r0, r1 in ((150, 143), (118, 114)):
    paint(img, mask_of((P, P), lambda d, k: (d.ellipse([a * k for a in (U - r0, V - r0, U + r0, V + r0)], fill=255), d.ellipse([a * k for a in (U - r1, V - r1, U + r1, V + r1)], fill=0))), (*INK, 235))
for a in range(8):
    q, big = a * math.pi / 4, 112 if a % 2 == 0 else 66
    tip = (U + big * math.sin(q), V - big * math.cos(q))
    for side, c in ((-1, (178, 40, 24, 255) if a % 2 == 0 else (120, 84, 50, 255)), (1, (246, 226, 184, 255))):
        d = ImageDraw.Draw(img)
        d.polygon([(U, V), tip, (U + 26 * math.sin(q + side * math.pi / 4), V - 26 * math.cos(q + side * math.pi / 4))], fill=c, outline=(*INK, 255))
for c, x, y in (("北", 0, -1), ("南", 0, 1), ("東", 1, 0), ("西", -1, 0)):
    kanji(c, U + x * 182, V + y * 184, 50, (92, 26, 14, 255))
seal("夜夢羅", 200, 1060, 66)
for x, y, q, t in ((700, 1850, 46, 0.2), (782, 1872, 34, 0.9), (1300, 1880, 30, 0.4), (1830, 330, 40, 0.5), (1760, 372, 28, 1.1)):
    flower(img, x, y, q, t)

# natrzeny okraj papiru, uvnitr je mapa cela
m = mask_of((P, P), lambda d, k: d.rounded_rectangle((26 * k, 26 * k, (P - 26) * k, (P - 26) * k), 30 * k, fill=255))
burn = m.filter(ImageFilter.GaussianBlur(70)).point(lambda v: 255 - v)
paint(img, burn, (92, 52, 22, 200))
img.putalpha(rough(m, 14, 9))
name = "MapaEn" if ENGLISH else "Mapa"
img.save(os.path.join(OUT, f"{name}.png"))
img.resize((900, 900), Image.LANCZOS).save(os.path.join(OUT, f"nahled_{name}.png"))
print("mapa hotova, stromu", len(spots))
