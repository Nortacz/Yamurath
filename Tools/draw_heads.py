"""Nakresli kuzi hlav z heads.py: barvu, vrasky, oboci, strniste, oholene temeno a relief. Bere puvodni kuzi hrdiny (Zdroje/Hlavy) a mista na hlave z prepare_heads.py.
python draw_heads.py [postava ...]"""
import os
import sys
import zlib

import numpy as np
from PIL import Image, ImageFilter

from heads import PEOPLE, beard, hair, step, turn

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje")
SRC, OUT = os.path.join(ROOT, "Hlavy"), os.path.join(ROOT, "Prevedeno", "Hlavy")
S = int(os.environ.get("KUZE", 2048))      # KUZE=1024 na rychly nahled
Image.MAX_IMAGE_PIXELS = None


def crop(name, mode="RGB"):
    return np.asarray(Image.open(f"{SRC}/{name}.png").convert(mode).crop((0, 0, 2458, 1638)).resize((S, S), Image.LANCZOS)).astype("f")


def raster(data, uv):
    """Vykresli hodnoty z rohu trojuhelniku do obrazku"""
    out = np.zeros((S, S, data.shape[-1]), "f")
    done = np.zeros((S, S), bool)
    xy = uv * (S, -S) + (0, S) - 0.5
    for t, d in zip(xy, data):
        (x0, y0), (x1, y1) = np.floor(t.min(0) - 0.6).astype(int), np.ceil(t.max(0) + 0.6).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, S - 1), min(y1, S - 1)
        a, b, c = t
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9 or x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        k1 = ((gx - a[0]) * (c[1] - a[1]) - (gy - a[1]) * (c[0] - a[0])) / area
        k2 = ((b[0] - a[0]) * (gy - a[1]) - (b[1] - a[1]) * (gx - a[0])) / area
        m = (k1 > -0.02) & (k2 > -0.02) & (k1 + k2 < 1.02)
        w = np.stack([1 - k1 - k2, k1, k2], -1)[m]
        out[gy[m], gx[m]] = w @ d
        done[gy[m], gx[m]] = True
    return out, done


def bleed(im, done, count=24):
    """Protahne okraje ven, aby nebyl videt sev"""
    im, done = im.copy(), done.copy()
    for _ in range(count):
        total, n = np.zeros_like(im), np.zeros((S, S), "f")
        for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m = np.roll(done, sh, ax)
            total += np.roll(im, sh, ax) * m[..., None]
            n += m
        new = ~done & (n > 0)
        im[new] = total[new] / n[new][:, None]
        done |= new
    return im


def blur(a, r):
    """Trikrat klouzavy prumer = skoro Gauss"""
    r = max(1, r * S // 2048)
    for ax in (0, 1) * 3:
        c = np.cumsum(np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)], mode="edge"), axis=ax, dtype="d")
        w = 2 * r + 1
        a = ((c[w:] - c[:-w]) if ax == 0 else (c[:, w:] - c[:, :-w])).astype("f") / w
    return a


def soft(rng, cell):
    cell = max(2, cell * S // 2048)
    r = rng.random((S // cell + 3, S // cell + 3)).astype("f")
    return np.clip(np.asarray(Image.fromarray(r).resize((S, S), Image.BICUBIC)), 0, 1)


TILE = np.random.default_rng(3).random((256, 256)).astype("f")


def grain(a, b):
    """Hladky sum v bodech (a, b), jedna bunka = 1; protazenim vzniknou chloupky"""
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)
    u, v = a - i, b - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    g = lambda x, y: TILE[x % 256, y % 256]  # noqa: E731
    return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v


def strokes(along, across, thick, long):
    return step(0.56, 0.74, grain(across / thick, along / long)) * (0.5 + 0.5 * grain(across / thick * 0.37 + 9, along / long + 5))


# vrasky: [(uhel, vyska)...], hloubka v cm, sirka v cm, od jakeho stari
LINES = [([(0, z + 0.05), (8, z + 0.12), (16, z), (26, z - 0.25), (36, z - 0.1)], 0.045, 0.10, a) for z, a in ((195.1, 0.4), (196.0, 0.2), (196.9, 0.3), (197.8, 0.55))]
LINES += [([(37, 191.1), (45, 192.2), (52, 193.0)], 0.035, 0.07, 0.3), ([(38, 190.7), (47, 191.0), (56, 191.3)], 0.04, 0.07, 0.2), ([(37, 190.3), (45, 189.7), (53, 189.0)], 0.035, 0.07, 0.4), ([(39, 190.5), (48, 190.3), (57, 190.1)], 0.03, 0.06, 0.6)]
LINES += [([(11, 190.3), (17, 189.5), (24, 189.2), (32, 189.7)], 0.06, 0.13, 0.1), ([(14, 189.4), (21, 188.6), (29, 188.4), (36, 188.8)], 0.045, 0.14, 0.5)]
LINES += [([(10.5, 187.8), (15, 186.6), (19, 185.2), (21.5, 183.6)], 0.085, 0.14, 0.0), ([(18, 183.2), (20, 181.9), (20, 180.6)], 0.06, 0.12, 0.35)]
LINES += [([(2.6, 192.0), (3.4, 193.2), (2.8, 194.4)], 0.05, 0.09, 0.15), ([(0, 191.3), (4, 191.0)], 0.035, 0.08, 0.3)]
LINES += [([(29, 188.2), (33, 186.0), (32, 183.6), (28, 182.0)], 0.05, 0.13, 0.5), ([(37, 188.0), (42, 185.4), (41, 182.6)], 0.045, 0.13, 0.7), ([(46, 187.4), (51, 184.8), (50, 182.4)], 0.04, 0.13, 0.85)]
LINES += [([(0, z), (30, z + 0.1), (60, z + 0.5), (85, z + 1.2)], 0.05, 0.14, a) for z, a in ((177.6, 0.4), (176.0, 0.6), (174.2, 0.3), (172.3, 0.7))]
LINES += [([(x, 185.0), (x * 1.12, 185.7)], 0.03, 0.05, 0.65) for x in (2, 4.5, 7, 9.5, 12)] + [([(x, 183.0), (x * 1.1, 182.4)], 0.025, 0.05, 0.75) for x in (3, 6, 9)]


def wrinkles(age, a, z, r, rng):
    """Vyska kuze v cm: ryha a po stranach val"""
    h, crease = np.zeros((S, S), "f"), np.zeros((S, S), "f")
    a = a + (soft(rng, 90) - 0.5) * 3.0
    z = z + (soft(rng, 80) - 0.5) * 0.4 + (soft(rng, 20) - 0.5) * 0.05
    uneven = step(0.25, 0.7, soft(rng, 60))
    old = float(np.clip((age - 0.5) * 2, 0, 1))
    for points, deep, wide, since in LINES:
        # pri rozhovoru ma hlava asi 400 bodu, uzsi ryhy by nikdo nevidel
        deep, wide = deep * (1 + 1.6 * old), wide * (1 + 0.45 * old)
        k = float(np.clip((age - since) / 0.3, 0, 1.4))
        if k <= 0:
            continue
        best = np.full((S, S), 99.0, "f")
        for (a0, z0), (a1, z1) in zip(points, points[1:]):
            dx, dz = np.radians(a1 - a0) * r, z1 - z0
            px, pz = np.radians(a - a0) * r, z - z0
            t = np.clip((px * dx + pz * dz) / (dx * dx + dz * dz + 1e-9), 0, 1)
            best = np.minimum(best, np.hypot(px - t * dx, pz - t * dz))
        # k obema koncum se ryha ztraci
        ends = np.minimum.reduce([np.hypot(np.radians(a - q[0]) * r, z - q[1]) for q in ((points[0],) if points[0][0] > 1 else ()) + (points[-1],)])
        fade = step(0.0, 0.9, ends + 0.1)
        fade = fade * (0.35 + 0.3 * old + (0.65 - 0.3 * old) * uneven)
        g = np.exp(-(best / (wide * 1.5)) ** 2) * fade
        h += k * deep * 0.75 * (0.5 * np.exp(-(best / (wide * 4)) ** 2) * fade - 1.4 * g)
        # barva se v ryze jen jemne prohloubi, zbytek dela relief
        crease = np.maximum(crease, min(1, k) * fade * (0.45 * np.exp(-(best / (wide * 0.8)) ** 2) + 0.55 * np.exp(-(best / (wide * 2.4)) ** 2)))
    return h, crease


def leather(a, z, r, rng):
    """Site vrasek stare kuze: kolem oci a ust paprsky, na cele vodorovne, na tvarich sikmo, na krku pricne"""
    u = np.radians(a) * r
    bend, tilt = (soft(rng, 70) - 0.5) * 1.4, (soft(rng, 160) - 0.5) * 1.2
    ridge = lambda x, y: step(0.70, 1.0, 1 - np.abs(2 * grain(x, y) - 1))  # noqa: E731
    around = lambda x, y: (np.degrees(np.arctan2(z - y, u - x)), np.hypot(u - x, z - y))  # noqa: E731
    turn_, far = around(5.0, 190.9)
    eye = ridge(turn_ / 13 + bend, far / 3.5) * step(0.9, 1.5, far) * step(4.6, 2.6, far) * step(120, 80, np.abs(turn_ + 15))
    under = ridge((z + 0.09 * (u - 3.4) ** 2) / 0.42 + bend * 0.5, u / 2.6) * np.exp(-((u - 3.6) / 1.7) ** 4 - ((z - 189.3) / 1.0) ** 4)
    turn_, far = around(0.0, 184.0)
    mouth_ = ridge(turn_ / 11 + bend * 0.7, far / 3) * step(1.3, 1.8, far) * step(3.4, 2.4, far)
    brow = ridge((z + 0.3 * np.sin(u * 0.9)) / 0.85 + bend * 0.45, u / 5) * step(194.2, 195.2, z) * step(55, 35, a)
    cheek = np.maximum(ridge((u * 0.80 + z * 0.55) / 0.95 + bend, (z * 0.8 - u * 0.55) / 4.5 + tilt), 0.7 * ridge((u * 0.55 - z * 0.8) / 0.8 + bend + 40, (z * 0.55 + u * 0.8) / 3.0)) * step(28, 40, a) * step(95, 70, a) * step(189.8, 188.4, z) * step(178, 180, z)
    neck = np.maximum(ridge(z / 1.5 + bend * 0.6 + 7, u / 8), 0.8 * ridge(u / 1.7 + bend * 0.5, z / 7 + 3)) * step(180, 177.5, z)
    return np.maximum.reduce([eye, 0.8 * under, 0.75 * mouth_, 0.8 * brow, 0.5 * cheek, 0.35 * neck])


def paint(who, D0, N0, P, face, done, texel):
    look = PEOPLE[who]
    rng = np.random.default_rng(zlib.crc32(who.encode()))
    a, z = turn(P), P[..., 2]
    r = np.hypot(P[..., 0], P[..., 1] - 0.5)
    age = look["age"]
    target = np.array(look["skin"], "f")

    # puvodni kuze jen jako jemna kresba kolem cilove barvy, namalovane vlasy, oboci a cervene okraje pryc
    lum = D0.mean(-1)
    painted = ((lum < 72) & ((a > 34) | (z > 196.5))) | (D0[..., 0] > 200) & (D0[..., 1] < 90) | ~done
    eyebrow = np.exp(-((a - 26) / 17) ** 4 - ((z - 193.3) / 1.0) ** 4)
    neck = step(181, 176, z)
    beardy = step(186.6, 184.6, z) * step(9, 14, np.abs(P[..., 0]) * 0 + np.hypot((z - 183.9) * 1.6, np.abs(P[..., 0]) * 1.05) * 4.2) * step(178, 180, z + a * 0.02)
    hide = np.clip(blur(np.asarray(Image.fromarray((painted * 255).astype("uint8")).filter(ImageFilter.MaxFilter(31))).astype("f") / 255, 7) + 0.92 * eyebrow + 0.95 * beardy * (1 - 0.4 * look["stubble"]) + 0.7 * neck, 0, 1)
    ref = np.array((156, 124, 104), "f")
    rel = np.clip(D0 / ref, 0.25, 1.6)
    lips = step(1.10, 1.32, (D0[..., 0] / np.maximum(D0[..., 1], 1)) / 1.27) * step(186.2, 185.4, z) * step(4.2, 3.2, np.abs(P[..., 0])) * step(181.8, 182.6, z) * (P[..., 1] < -9)
    mottled = 1 + 0.07 * (soft(rng, 90) - 0.5) + 0.06 * (soft(rng, 24) - 0.5) + 0.07 * (soft(rng, 5) - 0.5)
    fill = np.dstack([mottled * (1 + 0.05 * (soft(rng, 60) - 0.5)), mottled, mottled * (1 - 0.05 * (soft(rng, 70) - 0.5))])
    rel = rel * (1 - hide[..., None]) + fill * hide[..., None]
    rel = rel * (1 - 0.25) + rel.mean(-1, keepdims=True) * 0.25 if age > 0.5 else rel
    D = target * rel
    D = D * (1 - 0.35 * lips[..., None]) + np.array((150, 88, 78), "f") * (target.mean() / 135) * 0.35 * lips[..., None]

    # stari: skvrny, zarudly nos, u kovare saze
    spots = step(0.74, 0.88, soft(rng, 30) * 0.75 + soft(rng, 9) * 0.25) * step(187, 191, z + 4 * step(40, 60, a))
    D *= 1 - spots[..., None] * age * age * 1.0 * np.array((0.16, 0.24, 0.30), "f")
    nose = np.exp(-((a / 11) ** 2) - ((z - 188) / 1.6) ** 2) + 0.6 * np.exp(-((a - 30) / 12) ** 2 - ((z - 187.4) / 1.8) ** 2)
    D *= 1 + nose[..., None] * (0.32 if who in ("Rybar", "Kovar") else 0.12) * np.array((0.10, -0.16, -0.16), "f")
    # prokrveni: tvare, usi a brada do cervena, celo do zluta, drobne skvrny
    here = lambda a0, z0, wa, wz: np.exp(-((a - a0) / wa) ** 2 - ((z - z0) / wz) ** 2)  # noqa: E731
    ear = step(8.2, 9.2, np.abs(P[..., 0])) * step(182, 185, z) * step(197, 194, z)
    blood = 0.8 * here(36, 187.6, 15, 1.9) + 0.9 * ear + 0.35 * here(0, 180.6, 16, 1.2) + 0.45 * here(26, 189.6, 14, 0.7) + 0.55 * (soft(rng, 44) - 0.5) + 0.35 * (soft(rng, 14) - 0.5)
    D *= 1 + blood[..., None] * (0.35 if who == "Duch" else 1.0) * np.array((0.07, -0.085, -0.09), "f")
    D *= 1 + here(0, 197.0, 40, 2.2)[..., None] * np.array((0.02, 0.0, -0.07), "f")
    if who == "Kovar":
        soot = step(0.35, 1.0, blur(soft(rng, 110), 14) * 0.7 + soft(rng, 8) * 0.3) * step(180, 184, z) * step(4, 24, a)
        D *= 1 - 0.38 * soot[..., None]

    # oholene temeno, vlasy na kuzi pod ucesem, strniste, oboci
    root, tip = (np.array(c, "f") for c in look["hair"])
    s = hair(P, who)
    knot = np.array(look.get("uzel", (0, 0, 0)), "f")
    shaved = step(0.0, 1.0, z - np.interp(a, (0, 30, 60, 75, 110, 130, 180), (198.6, 198.2, 192.5, 193.5, 191, 186.5, 184.5))) if look["style"] in ("holy", "celo") else np.zeros((S, S), "f")
    dots = soft(rng, 3) * 0.6 + soft(rng, 5) * 0.4
    D *= 1 - shaved[..., None] * (0.10 + 0.22 * step(0.45, 0.75, dots))[..., None] * np.array((1.0, 0.85, 0.72), "f")
    if look["style"] != "holy":
        axis = np.array((0, 0.5, 190), "f") - knot
        axis /= np.linalg.norm(axis)
        e2 = np.cross(axis, (1, 0, 0))
        way = P - knot
        ang, far = np.arctan2(way @ e2, way[..., 0]) * 14, np.linalg.norm(way, axis=-1)
        edge = step(-0.75, 0.5, s + 1.5 * (grain(ang / 0.09, far / 1.6) - 0.5))
        color = root + (tip - root) * (0.15 + 0.6 * grain(ang / 0.07, far / 2.5))[..., None]
        D = D * (1 - 0.94 * edge[..., None]) + color * 0.94 * edge[..., None]
    if look["stubble"]:
        zone = step(186.4, 185.0, z - 0.05 * np.maximum(a - 30, 0)) * step(84, 70, a) * step(176.5, 179, z) * (1 - lips) * step(1.2, 2.0, np.hypot(z - 183.9, P[..., 0] * 0.55) + 0.6)
        hairs = step(0.60, 0.80, grain(P[..., 0] / 0.045 + z * 3, z / 0.13) * 0.6 + soft(rng, 3) * 0.4)
        k = (zone * look["stubble"] * (0.22 + 0.5 * hairs))[..., None]
        D = D * (1 - k) + (root * 0.55 + tip * 0.45) * k
    # kuze pod vousy je zarostla, aby prameny nevypadaly prilepene
    grown = beard(P, who)
    if grown.any():
        way = grain((P[..., 0] + (z - 180) * 0.12 * np.sign(P[..., 0])) / 0.07, z / 1.1)
        k = step(0.25, 0.75, grown + 0.7 * (way - 0.5) * (grown < 0.97)) * 0.93
        D = D * (1 - k[..., None]) + (root + (tip - root) * (0.25 + 0.7 * grain(P[..., 0] / 0.06 + 31, z / 1.6))[..., None]) * k[..., None]
    arch = 193.05 + 0.55 * np.sin(np.clip((a - 9) / 32, 0, 1) * 2.7) - 0.45 * np.clip((a - 9) / 32, 0, 1)
    t = (a - 9) / 32
    wide = (0.36 - 0.20 * np.clip(t, 0, 1)) * (0.8 + 0.4 * look["brows"])
    u, v = np.radians(a) * r, z - arch
    lean = v - 0.45 * (np.clip(1 - t, 0, 1) - 0.35) * 0.6
    shape_ = step(-0.08, 0.28, t) * step(1.06, 0.62, t) * np.exp(-(np.abs(v) / wide) ** 3)
    k = np.clip(1.5 * shape_ * look["brows"] * (0.14 + 0.62 * strokes(u + lean * 0.6, lean - 0.35 * u, 0.05, 0.6) + 0.62 * strokes(u + 3 + lean * 0.4, lean - 0.22 * u + 7, 0.05, 0.6)), 0, 0.95)[..., None]
    D = D * (1 - k) + (root * 0.75 + tip * 0.25) * k

    # vrasky a jemne vrasneni stare kuze
    h, crease = wrinkles(age, a, z, r, rng)
    old = float(np.clip((age - 0.4) * 1.7, 0, 1))
    if old:
        web = leather(a, z, r, rng) * old
        h, crease = h - web * 0.045, np.maximum(crease, web * 0.38)
        # propadla mista tmavsi, kosti a vacky svetlejsi: ve hre to zastupuje stiny, ktere tak male tvary nevrhnou
        spot = lambda a0, z0, wa, wz: np.exp(-((a - a0) / wa) ** 2 - ((z - z0) / wz) ** 2)  # noqa: E731
        hollow = 0.9 * spot(48, 185.0, 13, 2.0) + 0.8 * spot(66, 192.6, 11, 2.0) + 0.7 * spot(15, 191.2, 5, 1.0) + 0.8 * spot(24, 188.0, 12, 0.45) + 0.5 * spot(24, 192.6, 12, 0.6) + 0.55 * spot(0, 181.9, 14, 0.5)
        bones = 0.8 * spot(36, 187.6, 11, 0.9) + 0.6 * spot(24, 189.0, 10, 0.55) + 0.6 * spot(27, 185.9, 5, 1.4) + 0.4 * spot(22, 195.0, 24, 0.7)
        D *= 1 - old * (0.34 * hollow - 0.13 * bones)[..., None] * np.array((0.85, 1.0, 1.0), "f")
    fine = (grain(np.radians(a) * r / 0.10, z / 0.22) - 0.5) * 0.010 * age * step(177, 183, z) + (dots - 0.5) * 0.004
    h = h + fine * (P[..., 1] < 3)
    D *= 1 - crease[..., None] * np.array((0.10, 0.15 - 0.03 * old, 0.16 - 0.04 * old), "f") * (1 + 1.6 * old)
    D *= (1 + np.clip(blur(h, 6) * 1.0, -0.08, 0.05))[..., None]
    D *= 1 - 0.35 * np.exp(-((a - 27) / 15) ** 4 - ((z - 190.6) / 0.9) ** 4)[..., None] * np.array((0.35, 0.6, 0.6), "f") * (0.4 + age)

    gy, gx = np.gradient(h)
    n = np.dstack([N0[..., 0] - gx / texel[..., 0], N0[..., 1] - gy / texel[..., 1], N0[..., 2]])
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    # mastna mista v pruhlednosti: celo, nos, licni kosti, vicka a rty; zarostla a oholena kuze je matna
    oil = 0.30 + 0.42 * here(0, 196.4, 34, 2.4) + 0.62 * here(0, 189.0, 11, 2.6) + 0.34 * here(34, 189.2, 14, 1.3) + 0.25 * here(26, 191.9, 15, 0.7) + 0.22 * here(0, 180.6, 14, 1.2) + 0.55 * lips
    oil = oil * (0.72 + 0.56 * soft(rng, 26)) * (1 - 0.35 * age) * (1 - 0.8 * np.clip(grown, 0, 1)) * (1 - 0.3 * shaved)
    # bez prosvitani okraju: barvu protahnout mimo hlavu
    D = np.dstack([bleed(D, done), np.clip(oil, 0, 1) * 255])
    Image.fromarray(np.clip(D, 0, 255).astype("uint8")).save(f"{OUT}/T_hlava_{who}_D.png")
    Image.fromarray(np.clip((n * 0.5 + 0.5) * 255, 0, 255).astype("uint8")).save(f"{OUT}/T_hlava_{who}_N.png")
    print("kuze", who, flush=True)


def shared():
    """Prameny z puvodnich vlasu a vedle nich hladky uces: R odstin vlasu, G od korene ke konci, B stin mezi vlasy, A pruhlednost; a lesk kuze"""
    get = lambda n: np.asarray(Image.open(f"{SRC}/T_Hair_MediumLength_{n}.png").convert("L").resize((1024, 1024), Image.LANCZOS)).astype("f")  # noqa: E731
    ident, along, depth, alpha = (get(n) for n in ("ID", "Roots", "Depth", "Opacity"))
    # stejny odstin jako hladky uces
    solid = alpha > 128
    ident = np.clip((ident - ident[solid].mean()) / ident[solid].std() * 52 + 140, 0, 255)
    # stin mezi vlasy: mista hlubsi nez okoli jsou tmava, jinak je pramen jedna sediva plocha
    depth = np.clip(150 + 4.5 * (depth - blur(depth, 7)) + 0.35 * (depth - 128), 20, 255)
    y, x = np.mgrid[0:1024, 0:1024].astype("f")
    rng = np.random.default_rng(8)
    lock = lambda n, seed: np.interp(x[0] + 3 * np.sin(y / 170 + seed), np.arange(n + 1) * 1024 / n, np.append(q := np.random.default_rng(seed).random(n), q[0]))  # noqa: E731
    fine = 0.6 * lock(300, 1) + 0.4 * lock(90, 2)
    gap = 0.55 * lock(70, 3) + 0.45 * lock(190, 4)
    smooth = np.dstack([255 * np.clip(0.1 + 0.9 * fine, 0, 1), 70 + 120 * lock(90, 5), 255 * (0.2 + 0.8 * step(0.25, 0.6, gap)), np.full((1024, 1024), 255.0)])
    both = np.concatenate([np.dstack([ident, along, depth, alpha]), smooth], 1)
    Image.fromarray(np.clip(both, 0, 255).astype("uint8")).save(f"{OUT}/T_prameny.png")


if __name__ == "__main__":
    who = [a for a in sys.argv[1:] if a in PEOPLE] or list(PEOPLE)
    d = np.load(f"{OUT}/hlava.npz")
    P, done = raster(d["pos"], d["uv"])
    gy, gx = np.gradient(P, axis=(0, 1))
    texel = np.clip(np.stack([np.linalg.norm(gx, axis=-1), np.linalg.norm(gy, axis=-1)], -1), 0.006, 0.08)
    D0 = crop("T_Greystone_Novaborn_Head_co")
    N0 = crop("T_Greystone_ToughTorsoNormalDemo") / 127.5 - 1
    shared()
    for w in who:
        paint(w, D0, N0, P, None, done, texel)
