"""Nakresli japonsky spodni panel, ram mapy a obrazky kouzel do Zdroje/Prevedeno/Panel, ve dvojnasobku rozmeru na obrazovce.
python make_ui.py; do hry je nahraje make_hud.py. Rozmery musi sedet s MetinHudWidget.cpp. Okna kresli make_windows.py."""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from kresba import FONTS, JADE, emboss, flower, mask_of, noise, paint, petal, rough

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READY = os.path.join(ROOT, "Zdroje", "Prevedeno")
OUT = os.path.join(READY, "Panel")
os.makedirs(OUT, exist_ok=True)
S = 2
random.seed(11)

W, H = 560, 124
ORBS, ORB_R = ((54, 72), (506, 72)), 36
LEVEL = (280, 27)
SLOTS = [145 + 52 * k + (10 if k >= 4 else 0) for k in range(6)]  # stredy
SLOT_Y, SLOT = 68, 48
IRON = [(0.0, (6, 5, 6)), (0.4, (34, 30, 32)), (0.7, (78, 70, 68)), (1.0, (176, 164, 150))]


def box(d, k, x0, y0, x1, y1, r, fill=255):
    d.rounded_rectangle([v * S * k for v in (x0, y0, x1, y1)], r * S * k, fill=fill)


def disc(d, k, x, y, r, fill=255):
    d.ellipse([v * S * k for v in (x - r, y - r, x + r, y + r)], fill=fill)


def ring(size, x, y, r0, r1):
    return mask_of(size, lambda d, k: (disc(d, k, x, y, r1), disc(d, k, x, y, r0, 0)))


def waves(size, r):
    """Vzor seigaiha: supinove vlny"""
    def draw(d, k):
        step = r * S * k
        for row in range(int(size[1] * k / step * 2) + 3, -1, -1):
            for col in range(-1, int(size[0] * k / step / 2) + 2):
                x, y = (col * 2 + row % 2) * step, row * step * 0.5
                for q, f in ((1.0, 255), (0.9, 0), (0.7, 255), (0.6, 0), (0.4, 255), (0.3, 0)):
                    d.ellipse([x - step * q, y - step * q, x + step * q, y + step * q], fill=f)
    return mask_of(size, draw)


def lacquer(base, mask, top=(58, 12, 10), bottom=(14, 5, 6)):
    """Cerveno-cerny lak s jemnym leskem nahore"""
    w, h = base.size
    y = np.linspace(0, 1, h)[:, None, None]
    rgb = np.array(top) * (1 - y) ** 1.6 + np.array(bottom) * (1 - (1 - y) ** 1.6)
    rgb = np.broadcast_to(rgb, (h, w, 3)) * (0.92 + 0.16 * np.asarray(noise((w, h), 9), "f")[..., None] / 255)
    paint(base, mask, Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.full((h, w), 255.0)]).astype("uint8"), "RGBA"))


def outline(outer, width):
    """Obruba podel okraje masky"""
    inner = outer.filter(ImageFilter.GaussianBlur(width * S * 0.9)).point(lambda v: 255 if v > 250 else 0).filter(ImageFilter.GaussianBlur(0.8))
    return ImageChops.subtract(outer, inner)


def beam(size, x0, x1, middle, rise, thick):
    """Prohnute brevno brany torii, konce stoupaji a jsou zkosene"""
    def draw(d, k):
        top, bottom = [], []
        for i in range(81):
            u = i / 40 - 1
            y = middle - rise * abs(u) ** 2.4
            top.append(((x0 + x1) / 2 + u * (x1 - x0) / 2, y))
            bottom.append(((x0 + x1) / 2 + u * ((x1 - x0) / 2 - thick * 0.45), y + thick))
        d.polygon([(x * S * k, y * S * k) for x, y in top + bottom[::-1]], fill=255)
    return mask_of(size, draw)


def tsuba(size, x, y, r):
    """Zastita katany: ctyrlistek mokko"""
    def draw(d, k):
        pts = []
        for i in range(181):
            a = i / 180 * 2 * math.pi
            pts.append(((x + r * (1 - 0.075 * abs(math.cos(2 * a)) ** 6) * math.cos(a)) * S * k, (y + r * (1 - 0.075 * abs(math.cos(2 * a)) ** 6) * math.sin(a)) * S * k))
        d.polygon(pts, fill=255)
    return mask_of(size, draw)


def panel():
    """Spodni panel jako brana torii: deska s policky, nahore prohnute brevno s cedulkou urovne, po stranach nadoby v zastite katany"""
    size = (W * S, H * S)
    under, over = Image.new("RGBA", size), Image.new("RGBA", size)
    board = mask_of(size, lambda d, k: box(d, k, 54, 38, 506, 113, 5))
    paint(under, ImageChops.offset(board, 0, 5).filter(ImageFilter.GaussianBlur(8)), (0, 0, 0, 190))
    lacquer(under, board, (40, 12, 10), (13, 6, 7))
    paint(under, ImageChops.multiply(waves(size, 10), board), (214, 150, 62, 30))
    emboss(under, outline(board, 2.0), 1.2, 4)
    # policka kouzel
    for x in SLOTS:
        emboss(under, mask_of(size, lambda d, k: box(d, k, x - SLOT / 2, SLOT_Y - SLOT / 2, x + SLOT / 2, SLOT_Y + SLOT / 2, 4)), 1.2, 4)
        paint(under, mask_of(size, lambda d, k: box(d, k, x - 22, SLOT_Y - 22, x + 22, SLOT_Y + 22, 2)), (8, 5, 6, 255))
    # zlabek zkusenosti
    emboss(under, mask_of(size, lambda d, k: box(d, k, 112, 95, 448, 109, 7)), 1.0, 4)
    paint(under, mask_of(size, lambda d, k: box(d, k, 114, 97, 446, 107, 5)), (10, 5, 6, 255))

    # brevna: cervene s cernou strechou a zlatymi konci
    red, roof = beam(size, 14, 546, 23, 13, 11), beam(size, 6, 554, 18, 15, 6)
    paint(over, ImageChops.offset(red, 0, 5).filter(ImageFilter.GaussianBlur(5)), (0, 0, 0, 170))
    lacquer(over, red, (196, 46, 26), (150, 26, 15))
    emboss(over, ImageChops.multiply(outline(red, 1.0), red), 0.8, 3)
    emboss(over, roof, 1.6, 4, IRON)
    caps = mask_of(size, lambda d, k: (box(d, k, 0, 0, 24, 40, 0), box(d, k, 536, 0, 560, 40, 0)))
    emboss(over, ImageChops.multiply(ImageChops.lighter(red, roof), caps), 1.2, 4, shadow=0)
    # cedulka gakuzuka s urovni
    plate = mask_of(size, lambda d, k: box(d, k, LEVEL[0] - 23, LEVEL[1] - 18, LEVEL[0] + 23, LEVEL[1] + 16, 3))
    emboss(over, plate, 1.6, 5)
    paint(over, mask_of(size, lambda d, k: box(d, k, LEVEL[0] - 20, LEVEL[1] - 15, LEVEL[0] + 20, LEVEL[1] + 13, 2)), (150, 18, 13, 255))

    for x, y in ORBS:
        guard = tsuba(size, x, y, 49)
        paint(over, ImageChops.offset(guard, 0, 5).filter(ImageFilter.GaussianBlur(6)), (0, 0, 0, 200))
        emboss(over, guard, 1.6, 4, IRON, 0)
        paint(over, ImageChops.multiply(waves(size, 5), guard), (224, 164, 74, 70))
        emboss(over, outline(guard, 2.0), 1.2, 5, shadow=0)
        emboss(over, ring(size, x, y, ORB_R - 2, ORB_R + 3), 1.3, 5)
        emboss(over, mask_of(size, lambda d, k: [disc(d, k, x + 43 * math.cos(a), y + 43 * math.sin(a), 1.7) for a in (math.pi / 4 + i * math.pi / 2 for i in range(4))]), 1.0, 5)
    hole = mask_of(size, lambda d, k: [disc(d, k, x, y, ORB_R - 2) for x, y in ORBS])
    keep = Image.new("RGBA", size)
    keep.paste(over, (0, 0), ImageChops.invert(hole))
    for (x, y), flip in zip(ORBS, (1, -1)):
        for fx, fy, r, t in ((-38, 34, 10, 0.2), (-24, 44, 12, 0.9)):
            flower(keep, (x + flip * fx) * S, (y + fy) * S, r * S, t)
    return under, keep


def target():
    size = (460 * S, 62 * S)
    img = Image.new("RGBA", size)
    m = mask_of(size, lambda d, k: d.polygon([(a * S * k, b * S * k) for a, b in ((22, 4), (438, 4), (456, 31), (438, 58), (22, 58), (4, 31))], fill=255))
    paint(img, ImageChops.offset(m, 0, 4).filter(ImageFilter.GaussianBlur(5)), (0, 0, 0, 170))
    lacquer(img, m)
    paint(img, ImageChops.multiply(waves(size, 11), m), (214, 150, 62, 34))
    emboss(img, outline(m, 2.4), 1.4, 4)
    emboss(img, mask_of(size, lambda d, k: box(d, k, 28, 34, 432, 52, 9)), 1.2, 4)
    paint(img, mask_of(size, lambda d, k: box(d, k, 31, 37, 429, 49, 6)), (10, 5, 6, 255))
    return img


def map_frame():
    """Ram kulate mapy 236 x 250, mapa ma polomer 100 kolem bodu (118, 118)"""
    size = (236 * S, 250 * S)
    img = Image.new("RGBA", size)
    paint(img, ring(size, 118, 120, 94, 108).filter(ImageFilter.GaussianBlur(7)), (0, 0, 0, 230))
    band = ring(size, 118, 118, 99, 114)
    lacquer(img, band, (62, 13, 10), (16, 6, 6))
    paint(img, ImageChops.multiply(waves(size, 7), band), (224, 164, 74, 130))
    emboss(img, ring(size, 118, 118, 98, 102.5), 1.6, 5)
    emboss(img, ring(size, 118, 118, 110.5, 115.5), 1.8, 5)
    emboss(img, mask_of(size, lambda d, k: disc(d, k, 118, 14, 13.5)), 2, 5)
    paint(img, mask_of(size, lambda d, k: disc(d, k, 118, 14, 10.5)), (164, 22, 16, 255))
    font = ImageFont.truetype(FONTS + "YuGothB.ttc", 15 * S)
    ImageDraw.Draw(img).text((118 * S, 14 * S), "北", font=font, fill=(255, 236, 200, 255), anchor="mm")
    for x, y, r, t in ((44, 206, 16, 0.3), (66, 224, 20, 1.0), (94, 232, 13, 0.6)):
        flower(img, x * S, y * S, r * S, t)
    return img


def arrow():
    img = Image.new("RGBA", (64, 64))
    m = mask_of((64, 64), lambda d, k: d.polygon([(a * k, b * k) for a, b in ((32, 5), (53, 57), (32, 45), (11, 57))], fill=255))
    paint(img, m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1)), (20, 8, 4, 255))
    emboss(img, m, 2, 5, shadow=0)
    return img


# --- obrazky kouzel ---------------------------------------------------------------------
N = 256


def glow(img, mask, color, *radii):
    for r in radii:
        paint(img, mask.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * 1.7))), (*color, 200))


def back(inner, outer):
    """Tusove pozadi: barva uprostred, tma na kraji, stopy stetce"""
    yy, xx = np.mgrid[0:N, 0:N]
    d = np.clip(np.hypot(xx - N / 2, yy - N / 2) / (N * 0.68), 0, 1)
    ink = np.asarray(noise((N, N), 21), "f") * 0.6 + np.asarray(noise((N, N), 7), "f") * 0.4
    d = np.clip(d + (ink / 255 - 0.5) * 0.5, 0, 1)[..., None]
    rgb = np.array(inner) * (1 - d) + np.array(outer) * d
    return Image.fromarray(np.dstack([rgb, np.full((N, N), 255.0)]).astype("uint8"), "RGBA")


def blade(name, height, turn, x, y, img, color=None):
    s = Image.open(os.path.join(READY, "Ikony", name + ".png")).convert("RGBA")
    s = s.crop(s.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox())
    s = s.resize((round(s.width * height / s.height), height), Image.LANCZOS).rotate(turn, Image.BICUBIC, expand=True)
    layer = Image.new("RGBA", (N, N))
    layer.paste(s, (round(x - s.width / 2), round(y - s.height / 2)))
    if color:
        glow(img, layer.getchannel("A"), color, 16, 7)
    img.alpha_composite(layer)
    return layer.getchannel("A")


def crescent(cx, cy, r, start, sweep, width):
    """Stopa seku: na koncich do ztracena"""
    def draw(d, k):
        a, b = [], []
        for i in range(61):
            t = i / 60
            q = math.radians(start + sweep * t)
            w = width * math.sin(math.pi * t ** 1.6)
            a.append(((cx + r * math.cos(q)) * k, (cy + r * math.sin(q)) * k))
            b.append(((cx + (r - w) * math.cos(q)) * k, (cy + (r - w) * math.sin(q)) * k))
        d.polygon(a + b[::-1], fill=255)
    return mask_of((N, N), draw)


def aura():
    img = back((40, 104, 190), (5, 10, 32))
    rays = mask_of((N, N), lambda d, k: [d.polygon([((128 + 20 * math.cos(a)) * k, (128 + 20 * math.sin(a)) * k), ((128 + 150 * math.cos(a - w)) * k, (128 + 150 * math.sin(a - w)) * k), ((128 + 150 * math.cos(a + w)) * k, (128 + 150 * math.sin(a + w)) * k)], fill=255) for a, w in [(i * math.pi / 7, random.uniform(0.03, 0.09)) for i in range(14)]])
    paint(img, rays.filter(ImageFilter.GaussianBlur(4)), (130, 200, 255, 90))
    for r, w in ((92, 5), (76, 2)):
        m = mask_of((N, N), lambda d, k: (d.ellipse([(128 - r) * k, (128 - r) * k, (128 + r) * k, (128 + r) * k], fill=255), d.ellipse([(128 - r + w) * k, (128 - r + w) * k, (128 + r - w) * k, (128 + r - w) * k], fill=0)))
        glow(img, m, (70, 160, 255), 6)
        paint(img, rough(m, 5, 1.2), (214, 240, 255, 230))
    blade("Moon", 250, -45, 128, 128, img, (90, 190, 255))
    return img


def spin():
    img = back((34, 116, 122), (4, 16, 26))
    for i in range(3):
        m = crescent(128, 128, 112, i * 120 - 20, 150, 40)
        glow(img, m, (70, 230, 220), 14, 6)
        paint(img, m, (232, 255, 250, 255))
        paint(img, crescent(128, 128, 74, i * 120 + 30, 120, 16), (150, 246, 236, 210))
    blade("Novice", 150, 30, 128, 128, img, (40, 150, 150))
    return img


def dash():
    img = back((186, 126, 32), (34, 14, 5))
    for y, x0, w in ((62, 20, 5), (92, -10, 9), (164, -10, 9), (196, 26, 5), (128, -20, 14)):
        m = mask_of((N, N), lambda d, k: d.polygon([(x0 * k, y * k), (210 * k, (y - w) * k), (236 * k, y * k), (210 * k, (y + w) * k)], fill=255))
        glow(img, m, (255, 176, 50), 7)
        paint(img, m.filter(ImageFilter.GaussianBlur(1.4)), (255, 236, 176, 170))
    for x in (150, 186, 222):
        m = mask_of((N, N), lambda d, k: d.polygon([(a * k, b * k) for a, b in ((x - 40, 40), (x - 18, 40), (x + 22, 128), (x - 18, 216), (x - 40, 216), (x, 128))], fill=255))
        paint(img, m.filter(ImageFilter.GaussianBlur(2)), (255, 208, 96, 60 + (x - 150)))
    blade("Greatsword", 236, -90, 122, 128, img, (255, 190, 70))
    return img


def slam():
    img = back((190, 52, 18), (32, 6, 6))
    ground = mask_of((N, N), lambda d, k: d.ellipse([-20 * k, 172 * k, 276 * k, 290 * k], fill=255))
    paint(img, rough(ground, 7, 3), (24, 9, 9, 235))
    def cracks(d, k):
        for a, n in ((-2.95, 7), (-2.5, 5), (-0.2, 7), (-0.62, 5), (0.35, 5), (2.75, 5), (1.57, 4), (1.0, 4), (2.15, 4)):
            x, y = 128, 196
            for i in range(n):
                q = a + random.uniform(-0.5, 0.5)
                nx, ny = x + 21 * math.cos(q), y + 11 * math.sin(q)
                d.line([x * k, y * k, nx * k, ny * k], fill=255, width=int((8 - i) * k * 0.8))
                x, y = nx, ny
    m = mask_of((N, N), cracks)
    glow(img, m, (255, 110, 20), 9, 4)
    paint(img, m, (255, 232, 150, 255))
    for r, w in ((104, 9), (74, 6)):
        arc = crescent(128, 196, r, 190, 160, w * 1.8)
        glow(img, arc, (255, 120, 30), 8)
        paint(img, arc, (255, 214, 140, 235))
    blade("Greatsword", 206, 180, 128, 104, img, (255, 130, 40))
    return img


def sigil(sign, n=768):
    """Svitici kruh na zem: kazda barva je jedna vrstva, ktera se ve hre otaci jinak, viz M_Seal v make_hud.py"""
    c = n / 2
    def rings(*radii):
        return lambda d, k: [d.ellipse([(c - r * c) * k, (c - r * c) * k, (c + r * c) * k, (c + r * c) * k], fill=f) for r, f in radii]
    outer = mask_of((n, n), rings((0.97, 255), (0.945, 0), (0.925, 255), (0.915, 0), (0.725, 255), (0.70, 0)))
    font = ImageFont.truetype(FONTS + "YuGothB.ttc", round(n * 0.075))
    for i, ch in enumerate("子丑寅卯辰巳午未申酉戌亥"):
        a = i * math.pi / 6
        tile = Image.new("L", (n // 6, n // 6))
        ImageDraw.Draw(tile).text((n // 12, n // 12), ch, font=font, fill=255, anchor="mm")
        tile = tile.rotate(-math.degrees(a), Image.BICUBIC)
        outer.paste(tile, (round(c + 0.82 * c * math.sin(a) - n / 12), round(c - 0.82 * c * math.cos(a) - n / 12)), tile)
        b = a + math.pi / 12
        x, y, q = c + 0.82 * c * math.sin(b), c - 0.82 * c * math.cos(b), n * 0.008
        ImageDraw.Draw(outer).ellipse([x - q, y - q, x + q, y + q], fill=255)
    def star(d, k):
        for turn in (0, math.pi / 4):
            pts = [((c + 0.67 * c * math.sin(turn + j * math.pi / 2)) * k, (c - 0.67 * c * math.cos(turn + j * math.pi / 2)) * k) for j in range(4)]
            d.line([*pts, pts[0], pts[1]], fill=255, width=round(n * 0.007 * k))
        for r, w in ((0.68, 0.008), (0.43, 0.012), (0.39, 0.004)):
            d.ellipse([(c - r * c) * k, (c - r * c) * k, (c + r * c) * k, (c + r * c) * k], outline=255, width=round(n * w * k))
    middle = Image.new("L", (n, n))
    ImageDraw.Draw(middle).text((c, c), sign, font=ImageFont.truetype(FONTS + "YuGothB.ttc", round(n * 0.27)), fill=255, anchor="mm")
    layers = [outer, mask_of((n, n), star), rough(middle, 5, 1.5)]
    # mekka zare kolem car
    layers = [ImageChops.lighter(m, m.filter(ImageFilter.GaussianBlur(n * 0.012)).point(lambda v: int(v * 0.75))) for m in layers]
    return Image.merge("RGB", layers)


under, over = panel()
art = dict(Panel=under, PanelVrch=over, Cil=target(), MapaRam=map_frame(), Sipka=arrow(), Kouzlo1=aura(), Kouzlo2=spin(), Kouzlo3=dash(), Kouzlo4=slam(), Znak1=sigil("剣"), Znak2=sigil("風"), Znak4=sigil("地"), ZnakLevel=sigil("昇"))
for name, img in art.items():
    img.save(os.path.join(OUT, name + ".png"))

# nahled pohromade
show = Image.new("RGBA", (1720, 560), (72, 92, 70, 255))
at = (300, 300)
show.alpha_composite(under, at)
for (x, y), c in zip(ORBS, ((170, 16, 12), (22, 60, 190))):
    paint(show, ImageChops.offset(mask_of(show.size, lambda d, k: disc(d, k, x, y, ORB_R)), *at), (*c, 255))
for i, x in enumerate(SLOTS[:4]):
    show.alpha_composite(art[f"Kouzlo{i + 1}"].resize((88, 88), Image.LANCZOS), (at[0] + x * S - 44, at[1] + SLOT_Y * S - 44))
show.alpha_composite(over, at)
show.alpha_composite(art["Cil"].resize((460, 62)), (20, 20))
show.alpha_composite(art["MapaRam"].resize((236, 250)), (520, 10))
show.alpha_composite(art["Sipka"], (800, 100))
for i in range(4):
    show.alpha_composite(art[f"Kouzlo{i + 1}"], (900 + 270 * i, 10))
show.convert("RGB").save(os.path.join(OUT, "nahled.png"))
print("panel hotovy")
