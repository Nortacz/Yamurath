"""Nakresli latky pro vesnicany: kimona s prekladanym limcem, pasem a japonskym vzorem na lemu a slamu. python draw_robes.py"""
import math
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Latky")
os.makedirs(OUT, exist_ok=True)
S, TOP = 2048, 176.0                    # vyska latky v cm, stejna jako v prepare_villagers.py
W = int(S * 0.72)                       # trup; vpravo od nej jsou pruhy limce (0.72 az 0.74) a rukavy
rng = np.random.default_rng(5)
yy, xx = np.mgrid[0:S, 0:S].astype("f")


def soft(cell, seed):
    r = np.random.default_rng(seed).random((S // cell + 2, S // cell + 2)).astype("f")
    return np.clip(np.asarray(Image.fromarray(r).resize((S, S), Image.BICUBIC)), 0, 1)


def waves(step):
    """Seigaiha, vlny z pulkruhu"""
    m = np.zeros((S, S), "f")
    for row in range(int(S / step * 2) + 3, -1, -1):
        y = row * step * 0.5
        y0, y1 = max(0, int(y - step)), min(S, int(y + step))
        if y0 >= y1:
            continue
        cx = np.round((xx[y0:y1] / step - row % 2) / 2) * 2 + row % 2
        q = np.hypot(xx[y0:y1] - cx * step, yy[y0:y1] - y) / step
        line = np.maximum.reduce([np.exp(-((q - t) * step / 2.2) ** 2) for t in (0.95, 0.66, 0.37)])
        m[y0:y1] = np.where(q < 1, line, m[y0:y1])
    return m


def leaves(step):
    """Asanoha, konopny list: trojuhelnikova mrizka s prickami do stredu"""
    im = Image.new("L", (S, S))
    d = ImageDraw.Draw(im)
    h = step * math.sqrt(3) / 2
    for j in range(-1, int(S / h) + 2):
        for i in range(-1, int(S / step) + 2):
            x, y = i * step + (j % 2) * step / 2, j * h
            for tri in (((x, y), (x + step, y), (x + step / 2, y + h)), ((x, y), (x + step / 2, y + h), (x - step / 2, y + h))):
                c = (sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3)
                d.line([*tri, tri[0]], fill=255, width=3)
                for p in tri:
                    d.line([p, c], fill=255, width=3)
    return np.asarray(im, "f") / 255


def blossoms(count, seed):
    im = Image.new("L", (S, S))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(seed)
    for _ in range(count):
        x, y, q, t = r.uniform(0, S), r.uniform(0, S), r.uniform(18, 40), r.uniform(0, 6)
        for k in range(5):
            a = t + k * 2 * math.pi / 5
            cx, cy = x + math.cos(a) * q * 0.62, y + math.sin(a) * q * 0.62
            d.ellipse((cx - q * 0.42, cy - q * 0.42, cx + q * 0.42, cy + q * 0.42), fill=230)
        d.ellipse((x - q * 0.16, y - q * 0.16, x + q * 0.16, y + q * 0.16), fill=90)
    return np.asarray(im, "f") / 255


def stripes(step):
    return (np.abs((xx / step) % 1 - 0.5) < 0.09).astype("f")


def at(u, z):
    """u = 0 az 1 kolem tela, 0.5 vpredu; z v cm"""
    return u * W, S * (1 - z / TOP)


def ramp(lo, hi, v):
    k = np.clip((v - lo) / (hi - lo), 0, 1)
    return k * k * (3 - 2 * k)


def mask(polygons):
    im = Image.new("L", (S, S))
    for p in polygons:
        ImageDraw.Draw(im).polygon([at(*q) for q in p], fill=255)
    return im


def band(points, wide):
    """Limec jako pas podel cary, sirka v cm vodorovne"""
    k = wide / 150                        # obvod hrudniku je asi 150 cm
    return [(u - k / 2, z) for u, z in points] + [(u + k / 2, z) for u, z in points[::-1]]


# leva pulka pres pravou, stejna cara jako OUTER v prepare_villagers.py
OUTER = [(0.5 + a / 360, z) for a, z in ((50, 171.6), (36, 168.6), (23, 164.6), (11, 160.4), (0, 156.6), (-12, 150.6), (-22, 142.5), (-30, 132), (-36, 120))]


def ridges(u, v, seed):
    """Hrany zahybu: sum v souradnicich (u, v), pro ktery je jedna bunka = 1; 1 na hrbetu, 0 v udoli"""
    t = np.random.default_rng(seed).random((64, 64)).astype("f")
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    g = lambda x, y: t[x % 64, y % 64]  # noqa: E731
    return 1 - np.abs(2 * ((g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b) - 1)


def folds():
    """Zahyby latky v cm: od pasu dolu dlouhe svisle, nad pasem se sbihaji k uzlu, na rukavu napric u lokte a zapesti"""
    z = (1 - yy / S) * TOP
    body, u, bend = xx < W, xx / W, (soft(210, 21) - 0.5) * 1.6 + (soft(90, 22) - 0.5) * 0.5
    skirt = ramp(106, 40, z) * (0.95 * ridges(u * 26 + bend * 1.6, z / 95, 23) + 0.35 * ridges(u * 61 + bend * 3, z / 60 + 9, 24))
    chest = ramp(121, 128, z) * ramp(176, 150, z) * 0.75 * ridges(u * 15 + (z - 121) * 0.055 * np.sign(u - 0.5) + bend * 2.2, z / 26 + bend, 25)
    pinch = np.exp(-((z - 122) / 7) ** 2 - 0) * 0.55 * ridges(u * 52 + bend, z / 18, 26) + np.exp(-((z - 101) / 8) ** 2) * 0.55 * ridges(u * 47 + bend, z / 18, 27)
    q = (xx - W) / (S - W)
    s = yy / S
    sleeve = (0.35 + 0.75 * np.exp(-((s - 0.45) / 0.13) ** 2) + 0.6 * np.exp(-((s - 0.9) / 0.12) ** 2)) * 0.9 * ridges(s * 17 + 1.5 * np.sin(q * 6.283) + bend * 1.7, q * 3 + bend, 28)
    return np.where(body, skirt + chest + pinch, sleeve)


FOLDS = folds()


def robe(name, cloth, lining, belt, pattern, ink, strength, hem=1.0):
    z = (1 - yy / S) * TOP
    base = np.array(cloth, "f") * (0.86 + 0.28 * soft(64, 1) * soft(9, 2) ** 0.4)[..., None]
    base *= (0.94 + 0.06 * np.sin(xx * 1.55) * np.sin(yy * 1.55) + 0.05 * rng.standard_normal((S, S)).astype("f"))[..., None]
    # vzor je plny na lemu a na konci rukavu, vys se ztraci
    body = xx < W
    sleeve = np.clip((yy / S - 0.02) / 0.86, 0, 1)
    where = np.where(body, ramp(62, 22, z) * hem, ramp(0.35, 0.8, sleeve)) * strength + 0.10 * strength
    k = (pattern * where)[..., None]
    base = base * (1 - k) + np.array(ink, "f") * k
    # lem
    for edge in (np.where(body, np.exp(-((z - 6) / 1.0) ** 2), 0), np.where(~body, np.exp(-((sleeve - 0.955) / 0.012) ** 2), 0)):
        base = base * (1 - 0.7 * edge[..., None]) + np.array(belt, "f") * 0.7 * edge[..., None]
    height = pattern * where * 0.25
    # v udoli zahybu je tma, na hrbetu je latka osahana
    base *= (0.70 + 0.34 * np.clip(FOLDS, 0, 1.1))[..., None]

    def lay(polygons, color, lift, shade=8):
        nonlocal base, height
        m = mask(polygons)
        dark = np.asarray(ImageChops.offset(m, 4, 7).filter(ImageFilter.GaussianBlur(shade)), "f")[..., None] / 255
        rise = np.asarray(m.filter(ImageFilter.GaussianBlur(2)), "f") / 255
        m = np.asarray(m.filter(ImageFilter.GaussianBlur(1)), "f")[..., None] / 255
        base = base * (1 - 0.55 * dark * (1 - m))
        col = np.array(color, "f") * (0.9 + 0.2 * soft(24, 7))[..., None] if not callable(color) else color()
        base = base * (1 - m) + col * m
        height += rise * lift

    # stin pod limcem (ten je z latky v prepare_villagers.py), prekryti az k lemu, pas
    lay([band(OUTER, 5.0)], tuple(c * 0.8 for c in cloth), 0.0, 22)
    lay([[(0.452, 104), (0.466, 104), (0.455, 2), (0.436, 2)]], tuple(c * 0.7 for c in cloth), 1.2, 12)
    sash = np.array(belt, "f") * (0.82 + 0.26 * (np.abs((z - 113) / 3.1 % 1 - 0.5) < 0.32))[..., None] * (0.9 + 0.2 * soft(20, 3))[..., None]
    lay([[(-0.01, 103.4), (1.0, 103.4), (1.0, 121.6), (-0.01, 121.6)]], lambda: sash, 2.2, 14)
    lay([[(0.475, 107), (0.545, 105), (0.55, 119), (0.47, 118)], [(0.49, 107), (0.515, 107), (0.50, 82), (0.47, 84)], [(0.515, 107), (0.54, 107), (0.558, 86), (0.53, 83)]], tuple(c * 0.82 for c in belt), 2.0, 10)
    for u0, u1, color in ((0.7212, 0.7302, lining), (0.7302, 0.7425, tuple(min(255, c * 0.66 + 10) for c in cloth))):
        x0, x1 = int(u0 * S), int(u1 * S)
        base[:, x0:x1] = np.array(color, "f") * (0.92 + 0.12 * soft(60, 6)[:, x0:x1])[..., None]
        height[:, x0:x1] = 0
    Image.fromarray(np.clip(base, 0, 255).astype("uint8")).save(f"{OUT}/T_roucho_{name}_D.png")
    return height


WAVES, LEAVES, FLOWERS = waves(52), leaves(120), blossoms(330, 4)
h = robe("starosta", (38, 48, 92), (232, 226, 210), (150, 118, 62), WAVES, (214, 220, 232), 0.85)
robe("lovec", (62, 74, 42), (196, 180, 140), (88, 50, 28), stripes(64), (34, 38, 22), 0.7, 0.4)
robe("mnich", (196, 98, 26), (240, 224, 190), (112, 30, 20), LEAVES, (232, 156, 60), 0.35)
robe("rybar", (88, 108, 118), (226, 222, 208), (54, 62, 70), WAVES, (36, 58, 84), 0.8)
robe("kupec", (74, 26, 70), (246, 232, 206), (208, 160, 52), FLOWERS, (236, 190, 92), 0.9)
robe("poustevnik", (206, 202, 190), (246, 244, 236), (70, 74, 82), LEAVES, (128, 146, 158), 0.55)

# spolecny relief: latka, limec a pas
collar = (xx > 0.7212 * S) & (xx < 0.7425 * S)
belt_ = (xx < W) & (np.abs((1 - yy / S) * TOP - 112.5) < 9.1)
gy, gx = np.gradient(h * 3.2 + np.where(collar, 0, FOLDS * np.where(belt_, 0.15, 1.0)) / 0.09)
n = np.dstack([-gx, gy, np.ones_like(gx)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).astype("uint8")).save(f"{OUT}/T_roucho_N.png")

# slama: paprsky ze stredu a kruhy provazku
q, a = np.hypot(xx - S / 2, yy - S / 2) / S * 72, np.arctan2(yy - S / 2, xx - S / 2)
straw = 0.72 + 0.16 * np.sin(a * 220 + 3 * soft(40, 8)) + 0.2 * soft(16, 9) - 0.34 * np.exp(-((q % 4.2 - 2.1) / 0.28) ** 2)
straw *= 1 - 0.35 * ramp(6, 0, q) - 0.25 * ramp(32.5, 34, q)
Image.fromarray(np.clip(np.array((164, 136, 94), "f") * straw[..., None], 0, 255).astype("uint8")).resize((1024, 1024), Image.LANCZOS).save(f"{OUT}/T_klobouk_D.png")
gy, gx = np.gradient(np.asarray(Image.fromarray(straw.astype("f")).resize((1024, 1024), Image.LANCZOS)) * 4.0)
n = np.dstack([-gx, gy, np.ones_like(gx)])
Image.fromarray(((n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5) * 255).astype("uint8")).save(f"{OUT}/T_klobouk_N.png")

# platno zblizka, 7,7 cm: osnova a utek ze 48 niti, kazda je jinak silna a jinak svetla; RG normala, B jas
M, T = 1024, 48
y, x = np.mgrid[0:M, 0:M].astype("f") / M * T
r = np.random.default_rng(31)
thick, tone, wob = r.uniform(0.78, 1.0, (2, T)), r.uniform(0.80, 1.12, (2, T)), np.sin(np.arange(M) / M * 6.2832 * 5)[:, None] * 0.05
warp_, weft = np.floor(x + wob).astype(int) % T, np.floor(y + wob.T).astype(int) % T
fx, fy = (x + wob) % 1 - 0.5, (y + wob.T) % 1 - 0.5
over = ((warp_ + weft) % 2 == 0)
round_ = lambda f, w: np.sqrt(np.clip(1 - (f / (0.5 * w)) ** 2, 0, 1))  # noqa: E731
a = round_(fx, thick[0][warp_]) * (0.55 + 0.45 * np.cos(fy * np.pi) * np.where(over, 1, -0.6))
b = round_(fy, thick[1][weft]) * (0.55 + 0.45 * np.cos(fx * np.pi) * np.where(over, -0.6, 1))
twist = 0.06 * np.where(a > b, np.sin((y * 5 + fx * 3) * 6.2832), np.sin((x * 5 + fy * 3) * 6.2832))
height = np.maximum(a, b) + twist * np.minimum(1, np.maximum(a, b) * 2)
shade = np.where(a > b, tone[0][warp_], tone[1][weft]) * (0.42 + 0.62 * height)
dx, dy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 5, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 5
k = 1 / np.sqrt(dx * dx + dy * dy + 1)
Image.fromarray(np.clip(np.dstack([127.5 - dx * k * 127.5, 127.5 + dy * k * 127.5, shade * 178]), 0, 255).astype("uint8")).save(f"{OUT}/T_tkanina.png")
print("latky hotovy")
