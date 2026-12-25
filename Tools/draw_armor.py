"""Namaluje zbroje hrdiny (cervene supiny, cerny lak, stribro se svitkem, lvi, draci) primo na tvar tela.
Vstup: Zdroje/Prevedeno/Zbroj/predloha (tvar a masky vyvezene z Greystone), vystup: T_Zbroj_<zbroj>_<dil>_{C,N,M}.png tamtez.
Pouziti: python draw_armor.py [N] [zbroj ...]. Vsechno je v cm: -y dopredu, z nahoru, x bokem."""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Zbroj")
SRC = os.path.join(OUT, "predloha")
PARTS = dict(Torso=([0], "Head_Torso", "Head_Torso_Mask01", "Head_Torso_Mask02"), Arms=([1], "ShoulderArms", "ShoulderArms_Mask01", "ShoulderArms_Mask02"), Legs=([2, 7], "Legs_Cloth", "Legs_Mask01", "Legs_Mask02"), Shield=([3], "SwordShieldFurHair", "Shield_Mask01", "Shield_Mask01"))
GOLD, IRON = (0.40, 0.255, 0.095), (0.13, 0.125, 0.12)
SKINS = {
    "Supiny": dict(plate="scales", deep=(0.150, 0.020, 0.012), color=(0.215, 0.008, 0.008), rim=(0.26, 0.135, 0.045), trim=GOLD, small=(0.105, 0.056, 0.018), rib=(0.085, 0.045, 0.018), web=(0.05, 0.006, 0.006), cloth=(0.135, 0.010, 0.011), pattern=(0.36, 0.22, 0.07), leather=(0.050, 0.024, 0.012), pants=(0.016, 0.018, 0.026)),
    "Stribro": dict(plate="engraved", deep=(0.150, 0.147, 0.142), color=(0.130, 0.128, 0.125), rim=(0.018, 0.017, 0.016), trim=(0.44, 0.43, 0.41), small=(0.150, 0.146, 0.140), rib=(0.075, 0.073, 0.071), web=(0.035, 0.033, 0.032), cloth=None, pattern=None, leather=(0.045, 0.026, 0.015), pants=(0.022, 0.018, 0.016)),
    "Lev": dict(plate="engraved", deep=(0.110, 0.056, 0.018), color=(0.070, 0.034, 0.012), rim=(0.32, 0.195, 0.062), trim=(0.46, 0.285, 0.092), small=(0.115, 0.063, 0.020), rib=(0.060, 0.032, 0.014), web=(0.045, 0.018, 0.008), cloth=(0.060, 0.020, 0.052), pattern=(0.36, 0.22, 0.07), leather=(0.060, 0.026, 0.011), pants=(0.020, 0.015, 0.012)),
    "Obsidian": dict(plate="engraved", deep=(0.034, 0.033, 0.034), color=(0.020, 0.020, 0.023), rim=(0.33, 0.20, 0.064), trim=(0.17, 0.162, 0.157), small=(0.120, 0.068, 0.022), rib=(0.045, 0.045, 0.05), web=(0.11, 0.008, 0.008), cloth=(0.105, 0.008, 0.009), pattern=(0.36, 0.22, 0.07), leather=(0.024, 0.018, 0.014), pants=(0.012, 0.012, 0.014)),
    "Drak": dict(plate="scales", deep=(0.020, 0.075, 0.044), color=(0.006, 0.058, 0.034), rim=(0.23, 0.15, 0.052), trim=(0.40, 0.255, 0.084), small=(0.085, 0.056, 0.020), rib=(0.035, 0.055, 0.04), web=(0.006, 0.022, 0.015), cloth=(0.012, 0.020, 0.018), pattern=(0.30, 0.20, 0.07), leather=(0.026, 0.020, 0.013), pants=(0.010, 0.012, 0.012)),
}
rng = np.random.default_rng(7)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))  # noqa: E731
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)  # noqa: E731


def raster(mats, n, shape, shade):
    """Pro kazdy bod textury: poloha 0-2, normala 3-5, delka bodu v cm 6-7, stin 8. S okrajem, aby svy nebyly videt."""
    k = np.isin(shape["m"], mats)
    p, uv, nor, ao = shape["p"][k] * 100, shape["uv"][k].copy(), shape["n"][k], shade[k]
    uv -= np.floor(uv.mean(1, keepdims=True))
    uv = np.stack([uv[..., 0] * n, (1 - uv[..., 1]) * n], -1) - 0.5
    e1, e2, d1, d2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0], uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    good = abs(det) > 1e-9
    r = np.where(good, 1 / np.where(good, det, 1), 0)
    tu = np.linalg.norm((e1 * d2[:, 1:] - e2 * d1[:, 1:]) * r[:, None], axis=1)
    tv = np.linalg.norm((e2 * d1[:, :1] - e1 * d2[:, :1]) * r[:, None], axis=1)
    out, hit = np.zeros((n, n, 9), "f4"), np.zeros((n, n), bool)
    lo, hi = np.clip(np.floor(uv.min(1) - 1).astype(int), 0, n - 1), np.clip(np.ceil(uv.max(1) + 1).astype(int), 0, n - 1)
    for t in np.nonzero(good)[0]:
        x, y = np.meshgrid(np.arange(lo[t, 0], hi[t, 0] + 1), np.arange(lo[t, 1], hi[t, 1] + 1))
        a, b = x - uv[t, 0, 0], y - uv[t, 0, 1]
        w1, w2 = (a * d2[t, 1] - d2[t, 0] * b) * r[t], (d1[t, 0] * b - a * d1[t, 1]) * r[t]
        w = np.stack([1 - w1 - w2, w1, w2], -1)
        m = (w >= -1e-6).all(-1)
        if m.any():
            w = w[m]
            out[y[m], x[m]] = np.concatenate([w @ p[t], w @ nor[t], np.full((len(w), 1), tu[t]), np.full((len(w), 1), tv[t]), (w @ ao[t])[:, None]], 1)
            hit[y[m], x[m]] = True
    full = hit.copy()
    for _ in range(max(4, n // 256)):
        near = cv2.dilate(full.astype("u1"), np.ones((3, 3), "u1")) > 0
        new = near & ~full
        weight = blur(full.astype("f4"), 1.0)[new][:, None] + 1e-6
        out[new] = np.stack([blur(out[..., i] * full, 1.0)[new] for i in range(9)], 1) / weight
        full |= near
    return out, hit, full


def noise(n, cells, octaves=4):
    total = np.zeros((n, n), "f4")
    for o in range(octaves):
        c = cells * 2 ** o
        if c >= n:
            break
        total += cv2.resize(rng.random((c, c), "f4"), (n, n), interpolation=cv2.INTER_CUBIC) * 0.5 ** o
    total -= total.min()
    return total / total.max()


def around(o, part):
    """Souradnice vzoru: u kolem tela nebo koncetiny, v dolu (u ruky k zapesti). Obe pulky tela jsou zrcadlove stejne."""
    x, y, z = abs(o[..., 0]), o[..., 1], o[..., 2]
    if part == "Torso":
        return 15.0 * np.arctan2(x, -(y - 3)), -z
    if part == "Legs":
        cx = np.interp(z, (5, 50, 105), (22.5, 19.0, 8.0))
        side = np.where(z > 78, 0, cx)
        return np.where(z > 78, 14.0, 7.5) * np.arctan2(x - side, -(y - 1)), -z
    axis = np.array([0.66, 0.0, -0.75])                                     # rameno (17, 0, 160) -> zapesti (60, 0, 111)
    a, across = (x - 17) * axis[0] + (z - 160) * axis[2], (x - 17) * -axis[2] + (z - 160) * axis[0]
    return 6.0 * np.arctan2(y - 2, across), a


def scales(u, v, w=2.1, step=1.25, length=2.35):
    """Prekladane spicate supiny: vyska, zlaty okraj, nahodny odstin kazde supiny"""
    h, rim, tone, done = np.zeros_like(u), np.zeros_like(u), np.zeros_like(u), np.zeros(u.shape, bool)
    first = np.floor((v - length) / step)
    for i in range(1, 5):
        row = first + i
        t = (v - row * step) / length
        shift = np.where(np.mod(row, 2) == 0, 0.0, 0.5)
        col = np.floor(u / w + shift)
        x = (u / w + shift - col - 0.5) * 2
        half = np.where(t < 0.42, 1.0, 1 - np.clip((t - 0.42) / 0.58, 0, 1) ** 1.55)
        m = (t >= 0) & (t <= 1) & (abs(x) <= half) & ~done
        edge = (half - abs(x)) * w * 0.5 * np.where(t > 0.42, 0.78, 1.0)
        h[m] = (0.16 * t + 0.075 * (1 - x * x) + 0.05 * np.exp(-((x * 9) ** 2)) - 0.05 * smooth(0.17, 0.02, edge) + 0.05 * smooth(0.2, 0.14, edge) * smooth(0.05, 0.1, edge))[m]
        rim[m] = smooth(0.20, 0.15, edge)[m]
        tone[m] = np.mod(np.sin(row * 12.9898 + col * 78.233) * 43758.5453, 1)[m]
        done |= m
    return h, rim, tone


def vines():
    """Karakusa: vlnovka se spiralami, dlazdice 9 x 9 cm; 1 = ryha"""
    k, im = 128, Image.new("L", (128 * 27, 128 * 27), 0)
    d = ImageDraw.Draw(im)

    def dot(x, y, r):
        d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=255)

    for row in range(-1, 7):
        for bay in range(-1, 7):
            x0, y0, up = bay * 4.5 + (row % 2) * 2.25, row * 4.5, 1 if bay % 2 else -1
            for s in np.linspace(0, 1, 160):
                dot(x0 + s * 4.5, y0 + up * 1.25 * np.sin(np.pi * s), 0.10)
            for s in np.linspace(0, 1, 500):
                ang, rad = 5.0 * np.pi * s, 1.42 * (1 - s) ** 0.8 + 0.12
                dot(x0 + 2.25 + rad * np.cos(np.pi / 2 * up + ang * up), y0 + up * 1.25 - up * 1.42 + rad * np.sin(np.pi / 2 * up + ang * up), 0.105 - 0.03 * s)
            dot(x0 + 2.25, y0 - up * 0.17, 0.26)
            for a in (0.5, 1.3, 2.2, 3.0):
                for s in np.linspace(0, 1, 40):
                    q = up * (np.pi / 2 + a)
                    dot(x0 + 2.25 + (1.45 + 0.62 * s) * np.cos(q + 0.35 * s), y0 - up * 0.17 + (1.45 + 0.62 * s) * np.sin(q + 0.35 * s), 0.17 * np.sin(np.pi * min(1, s * 0.85 + 0.12)))
    a = np.asarray(im.crop((9 * k, 9 * k, 18 * k, 18 * k)).resize((1024, 1024), Image.LANCZOS), "f4") / 255
    return a


def waves():
    """Seigaiha: vlny ze soustrednych oblouku, dlazdice 4 x 2 cm; 1 = vysita linka"""
    y, x = np.mgrid[0:512, 0:1024] / 256.0
    line, done = np.zeros_like(x), np.zeros(x.shape, bool)
    for row in range(3, -3, -1):
        cx = (np.floor(x / 2 + (row % 2) * 0.5) + 0.5 - (row % 2) * 0.5) * 2
        r = np.hypot(x - cx, y - (row + 1) * 1.0)
        m = (r < 1.0) & ~done & (y < (row + 1) * 1.0 + 0.001)
        line[m] = (smooth(0.36, 0.5, abs(np.mod(r * 3.6 + 0.4, 1) - 0.5)))[m]
        done |= m
    return line.astype("f4")


def tile(image, u, v, w, h):
    y, x = np.mod(v / h, 1) * image.shape[0], np.mod(u / w, 1) * image.shape[1]
    pad = cv2.copyMakeBorder(image, 1, 1, 1, 1, cv2.BORDER_WRAP)
    return cv2.remap(pad, (x + 1).astype("f4"), (y + 1).astype("f4"), cv2.INTER_LINEAR)


def lion(x, y):
    """Reliefni lvi hlava (x od stredu bokem, y nahoru, polomer 1): vyska v cm a kde lezi"""
    r, blob = np.hypot(x, y), lambda cx, cy, rx, ry, top: top * np.sqrt(np.clip(1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2, 0, 1))  # noqa: E731
    h = 0.35 * np.sqrt(np.clip(1.1 - r * r, 0, 1))
    # hriva: dve rady stocenych pramenu
    for ring, count, size in ((0.93, 10, 0.185), (0.72, 8, 0.165)):
        for i in range(count):
            a = np.pi * (i + 0.5) / count - np.pi / 2
            cx, cy = ring * np.cos(a), ring * np.sin(a)
            q, ang = np.hypot(x - cx, y - cy) / size, np.arctan2(y - cy, x - cx)
            curl = 0.30 * np.sqrt(np.clip(1.15 - q * q, 0, 1)) + 0.07 * np.cos(q * 9 + ang) * (q < 1)
            h = np.maximum(h, (0.30 + curl) * (q < 1.05))
    face = 0.62 * np.sqrt(np.clip(1 - (x / 0.62) ** 2 - ((y + 0.02) / 0.68) ** 2, 0, 1))
    h = np.where(face > 0.05, np.maximum(h * (face < 0.2), 0.25 + face * 0.75), h)
    for b in (blob(0.52, 0.52, 0.16, 0.18, 0.95), blob(0.0, 0.22, 0.12, 0.42, 0.98), blob(0.0, -0.10, 0.21, 0.13, 1.18), blob(0.19, -0.27, 0.22, 0.17, 1.06), blob(0.42, -0.10, 0.16, 0.2, 0.9), blob(0.0, -0.66, 0.24, 0.13, 0.92)):
        h = np.maximum(h, b)
    h += 0.24 * np.exp(-(((y - 0.30 - 0.32 * abs(x - 0.10)) / 0.055) ** 2)) * smooth(0.55, 0.42, x) * smooth(0.02, 0.09, x)     # oboci
    eye = np.hypot((x - 0.27) / 0.125, (y - 0.13 - 0.25 * (x - 0.27)) / 0.085)
    h = np.where(eye < 1.25, 0.52, h)
    h = np.maximum(h, np.where(eye < 0.95, 0.62 + 0.2 * np.sqrt(np.clip(1 - eye * eye, 0, 1)), 0))
    h -= 0.34 * np.exp(-((np.hypot((x - 0.095) / 0.05, (y + 0.125) / 0.035)) ** 4))                                      # nozdry
    mouth = smooth(0.075, 0.05, abs(y + 0.475 + 0.18 * (x - 0.05) ** 2)) * smooth(0.40, 0.33, x)
    h = h * (1 - mouth) + 0.12 * mouth
    for cx, size in ((0.235, 0.05), (0.085, 0.032)):
        h = np.maximum(h, np.where((y > -0.62) & (y < -0.40), 0.85 * np.clip(1 - abs(x - cx) / (size * np.clip((y + 0.62) / 0.16, 0.05, 1)), 0, 1) ** 0.5, 0))  # tesaky
    h += 0.03 * np.sin(np.arctan2(y + 0.3, x + 1e-3) * 26) * smooth(0.3, 0.45, x) * (face > 0.05) * smooth(-0.1, -0.3, y)       # vousy
    return h, smooth(1.12, 1.05, r), eye < 0.95


def scroll(x, z):
    """Zastera jako stary svitek: sloupce znaku odprava doleva. Vraci inkoust 0-1"""
    k = 40
    im = Image.new("L", (24 * k, 84 * k), 0)
    d, f = ImageDraw.Draw(im), ImageFont.truetype("C:/Windows/Fonts/DFKai71.ttf", int(3.7 * k))
    for c, text in enumerate(("夜夢羅守護者", "明鏡止水一心劍", "花鳥風月天地人")):
        for i, ch in enumerate(text):
            d.text(((12 + 3.7 - c * 3.7) * k, (19.5 + i * 4.7) * k), ch, font=f, fill=255, anchor="mm", stroke_width=3)
    a = np.asarray(im, "f4") / 255
    return cv2.remap(a, ((x + 12) * k).astype("f4"), ((118 - z) * k).astype("f4"), cv2.INTER_LINEAR, borderValue=0)


def paint(part, name, n, shape, shade):
    mats, base, m1, m2 = PARTS[part]
    load = lambda what: np.asarray(Image.open(f"{SRC}/T_Greystone_{what}.png").convert("RGB").resize((n, n), Image.LANCZOS), "f4") / 255  # noqa: E731
    skin, o, (nm, k1, k2, wear) = SKINS[name], None, map(load, (f"{base}_normals", m1, m2, f"{base}_RGB"))
    o, hit, full = raster(mats, n, shape, shade)
    x, y, z = o[..., 0], o[..., 1], o[..., 2]
    u, v = around(o, part)
    on = lambda a: smooth(0.35, 0.65, a)  # noqa: E731
    if part == "Torso":
        gold, leather, small, pants, cloth = on(k1[..., 0]), on(k1[..., 2]), on(k2[..., 1]), 0 * x, 0 * x
        px, py = np.meshgrid(np.arange(n) / n, np.arange(n) / n)
        rib = ((px > 0.665) & (py > 0.28) & (py < 0.80) & (gold < 0.5)).astype("f4")
        head = (y > 15) & (py < 0.62)
        small = np.maximum(small, head)
        rib = rib * (1 - head)
        web = 0 * x
    elif part == "Arms":
        gold, leather, small, pants, cloth = np.maximum(on(k2[..., 1]), on(k1[..., 2])), on(k1[..., 1]), on(k2[..., 0]), 0 * x, 0 * x
        rib = 0 * x
        plate_here = (abs(x) < 38) & (z > 146) & (y < 12)
        web = (~plate_here & (gold < 0.5) & (small < 0.5) & (z > 134)).astype("f4")
        hand = ((z < 118) & (gold < 0.5)).astype("f4")
        small = np.maximum(small, hand * (1 - leather))
    elif part == "Shield":
        gold, leather = np.maximum(on(k1[..., 0]), on(k1[..., 2])), on(k1[..., 1])
        small, pants, cloth, rib, web = (0 * x for _ in range(5))
        straps = (x < 0) & (x > -34)
        leather = np.maximum(leather, straps) * (1 - gold)
        blade = ((x < -36) & (gold < 0.5)).astype("f4")
        u, v = np.meshgrid(np.arange(n) * np.median(o[..., 6][hit]), np.arange(n) * np.median(o[..., 7][hit]))
    else:
        gold, pants = np.maximum(on(k1[..., 0]), on(k2[..., 0])), on(k1[..., 1])
        soft = on(k1[..., 2]) * (1 - gold)
        strap = blur((soft > 0.5).astype("f4"), n / 60) < 0.80                                  # uzke pasky jsou kuze, sirsi plochy latka
        boots = (z < 47)
        apron = (abs(x) < 12) & (y < -4) & (z < 103) & (z > 30)                                  # zastera vpredu je cela z latky
        leather = soft * (boots | (strap & (z > 60))) * ~apron
        cloth, small, rib, web = soft - leather, on(k2[..., 1]) * 0, 0 * x, 0 * x
        gold = gold * ~(on(k2[..., 1]) > 0.5)
        leather = np.maximum(leather, on(k2[..., 1]))
    soft = np.clip(leather + pants + cloth, 0, 1)
    plate = np.clip(1 - gold - soft - small - rib - web, 0, 1)

    grunge, fine, big = noise(n, 24, 5), noise(n, n // 6, 2), noise(n, 7, 4)
    color, metal, rough = np.zeros((n, n, 3), "f4"), np.zeros((n, n), "f4"), np.zeros((n, n), "f4")
    h = np.zeros((n, n), "f4")                                                                 # kresleny relief v cm

    def lay(mask, c, m, r):
        nonlocal color, metal, rough
        c = np.asarray(c, "f4")
        color = color * (1 - mask[..., None]) + (c if c.ndim == 3 else c[None, None]) * mask[..., None]
        metal, rough = metal * (1 - mask) + m * mask, rough * (1 - mask) + r * mask

    one = np.ones_like(x)
    chips = np.zeros_like(x)
    if skin["plate"] == "scales":
        sh, rim, tone = scales(u, v)
        lay(one, np.array(skin["color"], "f4") * (0.62 + 0.76 * tone)[..., None], 0.0, 0.40 + 0.10 * tone)
        lay(rim * 0.6, skin["rim"], 1.0, 0.44)
        h += sh * plate
        chips = plate * (1 - rim)
    else:
        groove = tile(VINES, u, v, 9.0, 9.0)
        dents = blur(noise(n, n // 28, 1), n / 900)
        lay(one, np.array(skin["color"], "f4") * (0.80 + 0.35 * big)[..., None], 1.0, 0.42 + 0.16 * grunge)
        lay(groove * 0.92, skin["rim"], 0.6, 0.72)
        h += (0.06 * dents - 0.085 * groove) * plate
    lay(rib, skin["rib"], 1.0, 0.50)
    lay(web, skin["web"], 0.25, 0.58)
    lay(leather, np.array(skin["leather"], "f4") * (0.65 + 0.8 * big)[..., None], 0.0, 0.62)
    lay(pants, np.array(skin["pants"], "f4") * (0.75 + 0.5 * grunge)[..., None], 0.0, 0.86)
    if skin["cloth"]:
        line = tile(WAVES, u if part != "Legs" else x, v, 7.6, 3.8)
        lay(cloth, np.array(skin["cloth"], "f4") * (0.75 + 0.5 * big)[..., None], 0.0, 0.84)
        lay(cloth * line * 0.6, skin["pattern"], 0.4, 0.62)
        h += 0.02 * line * cloth
    else:
        ink = scroll(x, z) * (y < 0) * (z < 104) * smooth(0.15, 0.45, grunge + 0.12)
        paper = np.array((0.42, 0.315, 0.175), "f4") * (0.50 + 0.75 * big)[..., None] * (0.8 + 0.3 * fine)[..., None]
        paper = paper * (1 - 0.55 * smooth(52, 34, z))[..., None]                               # dole zaspinene
        lay(cloth, paper, 0.0, 0.88)
        lay(cloth * ink, (0.012, 0.010, 0.009), 0.0, 0.8)
    lay(small, skin["small"], 1.0, 0.46)
    # siroke plochy maji tmavou barvu zbroje, zlato zustava na lemech
    cm = np.median(o[..., 6][hit])
    solid = cv2.morphologyEx((gold > 0.4).astype("u1"), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(0.9 / cm) | 1,) * 2))
    wide = smooth(0.45, 1.1, cv2.distanceTransform(solid, cv2.DIST_L2, 5) * cm)[..., None]
    lay(gold, (np.array(skin["trim"], "f4") * (1 - wide) + np.array(skin["deep"], "f4") * wide) * (0.60 + 0.50 * big)[..., None], 1.0, 0.36 + 0.16 * grunge)
    h += 0.012 * fine * (soft + gold)
    if part == "Shield":
        # cepel: svetle ostri oddelene vlnou (hamon), tmavsi stred
        far = cv2.distanceTransform(hit.astype("u1"), cv2.DIST_L2, 5) * np.median(o[..., 6][hit])
        temper = smooth(1.5, 1.25, far + 0.45 * (noise(n, n // 20, 2) - 0.5))
        lay(blade, np.array((0.27, 0.265, 0.26), "f4") * (0.85 + 0.3 * grunge)[..., None] * (1 + 0.75 * temper)[..., None], 1.0, 0.40 - 0.12 * temper + 0.10 * grunge)
        h *= 1 - blade
        chips *= 1 - blade

    if name == "Lev" and part == "Torso":
        lh, where, eye = lion(abs(x) / 8.6, (z - 148.0) / 8.6)
        where = where * (y < -8) * (o[..., 4] < 0.1)
        nm = nm * (1 - 0.75 * where[..., None]) + np.array((0.5, 0.5, 1.0), "f4") * 0.75 * where[..., None]
        h = h * (1 - where) + lh * 1.5 * where
        lay(where, np.array(skin["trim"], "f4") * (0.9 + 0.2 * big)[..., None], 1.0, 0.38 + 0.1 * grunge)
        lay(where * eye, (0.30, 0.015, 0.008), 0.0, 0.16)
        chips *= 1 - where

    # relief do normal mapy: +x vpravo, +y dolu, jako ma puvodni
    cm_u, cm_v = np.clip(o[..., 6], 0.01, 1), np.clip(o[..., 7], 0.01, 1)
    h = h.astype("f4")
    gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, scale=1 / 8) / cm_u, cv2.Sobel(h, cv2.CV_32F, 0, 1, scale=1 / 8) / cm_v
    inner = cv2.erode(hit.astype("u1"), np.ones((5, 5), "u1"))
    lim = 1.1 * inner
    b = nm * 2 - 1
    nx, ny = b[..., 0] - np.clip(gx, -lim, lim), b[..., 1] - np.clip(gy, -lim, lim)
    nz = np.clip(b[..., 2], 0.25, 1)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    nrm = (np.stack([nx, ny, nz], -1) / length[..., None]).astype("f4")

    # hrany se odiraji, v prohlubnich je spina a stin
    curve = cv2.Sobel(nrm[..., 0], cv2.CV_32F, 1, 0, scale=1 / 8) + cv2.Sobel(nrm[..., 1], cv2.CV_32F, 0, 1, scale=1 / 8)
    curve *= inner
    s = n / 2048
    convex = sum(blur(curve, a * s) * a for a in (1.2, 3, 7)) * 2.2
    edge, dip = np.clip(convex, 0, 1), np.clip(-convex, 0, 1)
    hollow = np.clip((blur(h, 5 * s) - h) * 9, 0, 1)
    ao = np.clip(o[..., 8], 0, 1)
    dirt = np.clip(1.15 * dip + 0.9 * hollow + 0.28 * smooth(0.45, 0.85, grunge), 0, 1)
    shadow = 0.16 + 0.84 * smooth(0.10, 0.95, ao)
    worn = smooth(0.28, 0.75, edge * (0.45 + 0.9 * grunge))
    hard = 1 - soft
    lay(np.clip(worn * chips * 1.2, 0, 1), np.array((0.20, 0.155, 0.11), "f4"), 0.9, 0.5)          # odreny lak ukaze kov
    color *= (1 + 0.90 * worn * hard * (1 - chips))[..., None] * (1 + 0.5 * worn * soft)[..., None]
    dust = np.array((0.030, 0.022, 0.015), "f4")
    d = (0.80 * dirt * (0.75 + 0.25 * hard))[..., None]
    color = color * (1 - d) + dust * d
    color *= shadow[..., None]
    metal = np.clip(metal * (1 - 0.75 * dirt), 0, 1)
    rough = np.clip(rough + 0.26 * dirt - 0.09 * worn + 0.10 * (fine - 0.5), 0.26, 0.97)
    scratch = smooth(0.35, 0.8, wear[..., 0])
    color *= (1 + 0.5 * scratch * hard)[..., None]

    srgb = np.where(color <= 0.0031308, color * 12.92, 1.055 * np.clip(color, 1e-6, 1) ** (1 / 2.4) - 0.055)
    fill = full[..., None]
    save = lambda a, kind: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype("u1")).save(f"{OUT}/T_Zbroj_{name}_{part}_{kind}.png")  # noqa: E731
    save(srgb * fill, "C")
    save(np.where(fill, nrm * 0.5 + 0.5, (0.5, 0.5, 1.0)), "N")
    save(np.stack([np.clip(ao * (1 - 0.5 * dirt), 0, 1), rough, metal], -1) * fill, "M")
    print(name, part, "hotovo", flush=True)


def scratches(n=1024):
    """Jemne skrabance a tepani kovu, dlazdice: normala v RG, lesk v B"""
    k, im = 2, Image.new("F", (n * 2, n * 2), 0.0)
    d = ImageDraw.Draw(im)
    for _ in range(900):
        x, y, a, r = rng.random() * n * k, rng.random() * n * k, rng.normal(0.6, 0.9), rng.exponential(70) + 12
        for ox in (-n * k, 0, n * k):
            for oy in (-n * k, 0, n * k):
                d.line([(x + ox, y + oy), (x + ox + np.cos(a) * r * k, y + oy + np.sin(a) * r * k)], fill=float(rng.uniform(0.3, 1.0)), width=int(rng.integers(1, 4)))
    lines = np.asarray(im.resize((n, n), Image.BOX), "f4")
    wrap = lambda a, s: blur(np.tile(a, (3, 3)), s)[n:2 * n, n:2 * n]  # noqa: E731
    lumps = wrap(rng.random((n, n), "f4"), 22)
    lumps = (lumps - lumps.min()) / (lumps.max() - lumps.min())
    smudge = wrap(rng.random((n, n), "f4"), 7)
    smudge = (smudge - smudge.min()) / (smudge.max() - smudge.min())
    h = np.tile(lumps * 26 - lines * 1.1, (3, 3)).astype("f4")
    gx, gy = (cv2.Sobel(h, cv2.CV_32F, a, b, scale=1 / 8)[n:2 * n, n:2 * n] for a, b in ((1, 0), (0, 1)))
    save = np.stack([0.5 - gx * 0.5, 0.5 - gy * 0.5, np.clip(0.18 + 0.55 * smudge + 0.25 * lumps - 0.35 * lines + 0.06, 0, 1)], -1)
    Image.fromarray((np.clip(save, 0, 1) * 255).astype("u1")).save(f"{OUT}/T_Zbroj_skrabance.png")


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
    VINES, WAVES = vines(), waves()
    scratches()
    body, folds = dict(np.load(f"{SRC}/telo.npz", allow_pickle=True)), np.load(f"{SRC}/stiny.npz")["ao"]
    for who in sys.argv[2:] or SKINS:
        for piece in PARTS:
            paint(piece, who, size, body, folds)
