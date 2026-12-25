"""Pohori za krajem mapy a zasnezena sopka: vyskova mapa, eroze tekouci vodou, barva a normala do dvou textur a jeden lehky model.
A skalni stena kolem hratelne mapy.
python make_mountains.py -> Zdroje/Prevedeno/Hory/{T_hory_D.png,T_hory_N.png,hory.json,kraj.json}; do hry je vklada make_world.py"""
import json
import os
import subprocess

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Hory")
N, SIZE, EDGE = 1024, 8000.0, 384.0          # bodu, metru, kraj hratelne mapy od stredu
FUJI = (-1050.0, 3050.0)
CELL = SIZE / N
rnd = np.random.default_rng(7)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def layer(cells):
    return np.asarray(Image.fromarray(rnd.random((cells + 3, cells + 3)).astype("f")).resize((N, N), Image.BICUBIC, box=(1, 1, cells + 1, cells + 1)))


def fbm(cells, octaves, ridged=False):
    total, gain, weight = 0, 1.0, 0
    for i in range(octaves):
        n = layer(cells * 2 ** i)
        total, weight, gain = total + gain * ((1 - abs(2 * n - 1)) ** 2 if ridged else n), weight + gain, gain * 0.5
    return total / weight


def blur(a, r):
    for axis in (0, 1):
        c = np.cumsum(np.pad(a, [(r + 1, r) if k == axis else (0, 0) for k in (0, 1)], mode="edge"), axis, dtype="f8")
        a = (np.take(c, range(2 * r + 1, c.shape[axis]), axis) - np.take(c, range(c.shape[axis] - 2 * r - 1), axis)) / (2 * r + 1)
    return a.astype("f4")


def carve(h, lift, steps, dt, k, size=SIZE, steep=0.8):
    """Reky zarezavaji zvedajici se zem, viz povodi.ps1; vraci vysku a plochu povodi"""
    os.makedirs(OUT, exist_ok=True)
    n = len(h)
    h.astype("f4").tofile(f"{OUT}/h.bin")
    lift.astype("f4").tofile(f"{OUT}/u.bin")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(os.path.dirname(os.path.abspath(__file__)), "povodi.ps1"),
                    "-Dir", OUT, "-N", str(n), "-Cell", str(size / n), "-Steps", str(steps), "-Dt", str(dt), "-K", str(k), "-Steep", str(steep)], check=True)
    result = [np.fromfile(f"{OUT}/{x}.bin", "f4").reshape(n, n) for x in "ha"]
    for x in "hua":
        os.remove(f"{OUT}/{x}.bin")
    return result


def resize(a, n):
    return np.asarray(Image.fromarray(a.astype("f4")).resize((n, n), Image.BICUBIC))


axis = (np.arange(N) + 0.5) * CELL - SIZE / 2
X, Y = np.meshgrid(axis, axis)
square = np.maximum(abs(X), abs(Y))
R = np.hypot(X, Y)
warp = 420 * (fbm(5, 3) - 0.5)
ring = smooth(EDGE + 40, 1300, square + 0.6 * warp) * (1 - 0.45 * smooth(2600, 3900, R))
r = np.hypot(X - FUJI[0], Y - FUJI[1]) * (1 + 0.08 * (fbm(6, 4) - 0.5))
near = smooth(1700, 900, r)
fixed = square < EDGE + 25
lift = np.where(fixed, -1, 1e-3 * (ring * (0.25 + 1.1 * fbm(6, 4)) * (1 - 0.9 * near) + 0.02))
M = 512
h, area = carve(resize(fbm(80, 4) * 20, M) * ~fixed[::2, ::2], lift[::2, ::2], 70, 1e5, 1.1e-5)
h, area = carve(resize(h, N) + 5 * fbm(120, 3), lift, 8, 1e5, 1.1e-5)
h *= 640 / np.percentile(h, 99.8)
cone = 1400 * np.exp(-r / 640)
cone = np.where(r < 100, 1400 * np.exp(-100 / 640) - 40 * smooth(95, 30, r), cone) + 9 * fbm(120, 3) * smooth(2000, 900, r)
h = np.where(fixed, 0, np.maximum(h, cone) + 0.15 * np.minimum(h, cone))
h, area = carve(h, np.where(fixed, -1, 1e-6), 5, 2.5e4, 0.8e-5)
# suti a nanosy: hrany hrebenu zustanou, bunkova mrizka zmizi
h = 0.5 * h + 0.5 * blur(h, 1)
h[fixed] = 0
flow = np.log2(area)
print("vysky", h.min().round(), h.max().round(), np.percentile(h, (50, 90, 99)).round())

gy, gx = np.gradient(h, CELL)
n = np.stack([-gx, -gy, np.ones_like(h)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
steep = blur(n[..., 2], 1)
cave = np.clip((blur(h, 3) - h) / 9, -1, 1) * 0.5 + np.clip((blur(h, 14) - h) / 45, -1, 1) * 0.5
speck, patch = fbm(256, 2), fbm(20, 5)
wet = smooth(12, 17, flow)
mix = lambda a, b, k: a + (np.asarray(b) - a) * k[..., None]
rock = np.asarray([0.25, 0.235, 0.215]) * (0.72 + 0.55 * speck)[..., None]
c = mix(rock, np.asarray([0.30, 0.31, 0.16]), smooth(0.62, 0.80, steep + 0.12 * (patch - 0.5)))
tall = h + 260 * (patch - 0.5)
forest = smooth(0.52, 0.68, steep + 0.15 * (speck - 0.5)) * smooth(560, 380, tall)
c = mix(c, np.asarray([0.065, 0.105, 0.045]) * (0.6 + 0.9 * speck)[..., None], forest * (0.55 + 0.45 * smooth(0.35, 0.55, patch)))
peak = smooth(1500, 900, r)
snow = smooth(610, 720, h + 150 * (patch - 0.5) + 90 * cave + 60 * peak) * smooth(0.42, 0.60, steep + 0.1 * (speck - 0.5) + 0.12 * peak)
c = mix(c, np.asarray([0.86, 0.89, 0.95]) * (0.93 + 0.1 * speck)[..., None], snow)
c *= (1 - 0.42 * np.clip(cave, -0.6, 1) - 0.12 * wet * (1 - snow))[..., None]
# stin hor na hory: slunce ve hre stoji, takze staci spocitat jednou; smer je stejny jako v make_world.py
SUN = np.asarray([0.807, -0.429, 0.407])
flat = SUN[:2] / np.hypot(*SUN[:2])
rise, lit = SUN[2] / np.hypot(*SUN[:2]), np.ones_like(h)
for i in range(1, 150):
    dx, dy = np.rint(flat * i).astype(int)
    over = np.roll(h, (-dy, -dx), (0, 1)) - h - np.hypot(dx, dy) * CELL * rise
    lit = np.minimum(lit, 1 - smooth(-2, 6 + 0.05 * i * CELL, over))
lit = blur(lit, 1)
c *= (0.30 + 0.70 * lit)[..., None] * np.stack([0.9 + 0.1 * lit, 0.95 + 0.05 * lit, 1.05 - 0.05 * lit], -1)
# radek 0 obrazku je kraj s nejmensim Y, stejne jako V v materialu M_Hory
big = np.stack([resize(c[..., k], 2048) for k in range(3)], -1)
dots = np.asarray(Image.fromarray(rnd.random((2048, 2048)).astype("f4")))
dots = (dots + np.roll(dots, 1, 0) + np.roll(dots, 1, 1) + np.roll(dots, (1, 1), (0, 1))) / 4
big *= (1 + resize(forest * (1 - snow), 2048) * 1.5 * (dots - 0.5) + 0.35 * (dots - 0.5))[..., None]
Image.fromarray((np.clip(big, 0, 1) ** (1 / 2.2) * 255).astype("u1")).save(f"{OUT}/T_hory_D.png")
Image.fromarray(((n * 0.5 + 0.5) * 255).astype("u1")).resize((2048, 2048), Image.BICUBIC).save(f"{OUT}/T_hory_N.png")
step = 4
json.dump({"size": SIZE, "cell": CELL * step, "h": [[round(float(v), 1) for v in row] for row in blur(h, 1)[::step, ::step]]}, open(f"{OUT}/hory.json", "w"))
look = np.clip((n * SUN).sum(-1), 0, 1)[..., None] * np.asarray([1.0, 0.86, 0.66]) * 2.1 + np.asarray([0.30, 0.38, 0.5])
Image.fromarray((np.clip(c * look, 0, 1) ** (1 / 2.2) * 255).astype("u1")[::-1]).save(f"{OUT}/nahled_shora.jpg", quality=90)

# --- skalni stena na kraji mapy, sit 2 m jako teren v make_world.py ---
N, CELL = 512, 2.0                           # pocita se s presahem, aby stena nespadla hned za krajem
axis = np.arange(N) * CELL - N * CELL / 2
X, Y = np.meshgrid(axis, axis)
inside = EDGE - np.maximum(abs(X), abs(Y))
# kde se nic nestoji, vybihaji ze steny zebra dal do mapy
free = np.ones_like(X)
for x, y, near, far in ((-62, 318, 62, 100), (255, 290, 88, 120), (290, 100, 84, 110), (262, -222, 84, 115), (-285, 72, 66, 100), (-270, -205, 82, 115), (-222, -190, 70, 100), (0, -200, 90, 140), (10, 185, 66, 100)):
    free = np.minimum(free, smooth(near, far, np.hypot(X - x, Y - y)))
# tvrda a mekka skala: nekde siroky stit, jinde sedlo nebo osamely zub, at hreben neni pravidelny
hard = smooth(0.30, 0.72, fbm(13, 3))
front = 17 + 46 * free * fbm(9, 3) + 20 * fbm(24, 2)
solid = inside > front
lift = np.where(solid, -1, 1e-3 * (0.35 + 0.65 * smooth(0, 25, front - inside)) * (0.35 + 1.3 * hard))
h, _ = carve(fbm(60, 3) * 3 * ~solid, lift, 60, 4e4, 1.6e-5, N * CELL, 1.25)
h *= 0.65 + 0.5 * hard
h *= 88 / np.percentile(h[(inside > 0) & (inside < 10)], 98)
h = np.where(solid, 0, 0.7 * h + 0.3 * blur(h, 1))
print("stena", h.max().round(), h[(inside > 0) & (inside < 8)].mean().round())
cut = slice((N - 384) // 2, (N + 384) // 2 + 1)
json.dump([[round(float(v), 2) for v in row] for row in h[cut, cut]], open(f"{OUT}/kraj.json", "w"))
gy, gx = np.gradient(h, CELL)
shade = np.clip((-gx * SUN[0] - gy * SUN[1] + SUN[2]) / np.sqrt(gx * gx + gy * gy + 1), 0, 1)
Image.fromarray((shade[cut, cut] * 255).astype("u1")[::-1]).resize((768, 768)).save(f"{OUT}/nahled_kraj.jpg", quality=90)
print("HOTOVO")
