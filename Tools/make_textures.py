"""Vlastni textury bez Unrealu: kamenna dlazba (barva + normala DX) a sum na mraky. Vysledek jde do Zdroje/Prevedeno, do hry je nahraje make_nature.py."""
import os

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje")
OUT = os.path.join(ROOT, "Prevedeno")
rng = np.random.default_rng(5)


def smooth(lo, hi, x):
    k = np.clip((x - lo) / (hi - lo), 0, 1)
    return k * k * (3 - 2 * k)


def noise(n, cells):
    """Hladky sum, ktery na okraji navazuje sam na sebe"""
    g = rng.random((cells, cells), "f")
    p = np.arange(n, dtype="f") * cells / n
    i, f = p.astype(int), p % 1
    f = f * f * (3 - 2 * f)
    rows = g[:, i] * (1 - f) + g[:, (i + 1) % cells] * f
    return rows[i] * (1 - f[:, None]) + rows[(i + 1) % cells] * f[:, None]


def fbm(n, cells, octaves, gain=0.5):
    a = [gain ** k * noise(n, cells * 2 ** k) for k in range(octaves)]
    return sum(a) / sum(gain ** k for k in range(octaves))


def photo(asset, n):
    return np.asarray(Image.open(f"{ROOT}/PolyHaven/{asset}/{asset}_diff_2k.jpg").convert("RGB").resize((n, n), Image.LANCZOS), "f") / 255


def paving(n=2048, stones=62):
    """Nepravidelne ploche kameny s mechem ve sparach; jedno opakovani jsou 4 metry"""
    p = rng.random((stones, 2)).astype("f")
    grid = np.stack(np.meshgrid(*[np.arange(128, dtype="f") / 128] * 2), -1).reshape(-1, 2)
    wrap = lambda d: d - np.round(d)
    for _ in range(12):                 # rovnomerne kameny: kazdy stred se posune do teziste
        d = wrap(grid[:, None] - p)
        own = (d ** 2).sum(-1).argmin(1)
        p = np.stack([(p[k] + d[own == k, k].mean(0)) % 1 for k in range(stones)])
    y, x = np.meshgrid(*[np.arange(n, dtype="f") / n] * 2, indexing="ij")
    x, y = x + 0.012 * (fbm(n, 9, 4) - 0.5), y + 0.012 * (fbm(n, 9, 4) - 0.5)
    first, second = (np.full((n, n), 9.0, "f") for _ in range(2))
    a, b = (np.zeros((n, n), int) for _ in range(2))
    for k, (px, py) in enumerate(p):
        d = wrap(x - px) ** 2 + wrap(y - py) ** 2
        nearer, middle = d < first, (d >= first) & (d < second)
        second, b = np.where(nearer, first, np.where(middle, d, second)), np.where(nearer, a, np.where(middle, k, b))
        first, a = np.where(nearer, d, first), np.where(nearer, k, a)
    edge = (second - first) / (2 * np.sqrt((wrap(p[a] - p[b]) ** 2).sum(-1)))      # vzdalenost ke spare, 1 = 4 metry
    rock, moss = photo("cliff_side", n), photo("forest_ground_04", n)
    grain = (rock @ np.array([0.3, 0.59, 0.11], "f"))
    grain = (grain - grain.mean()) / grain.std()
    joint = smooth(0.0085, 0.0035, edge + 0.004 * (fbm(n, 24, 3) - 0.5))
    tone = np.array([[0.40, 0.39, 0.37], [0.45, 0.42, 0.37], [0.34, 0.36, 0.38], [0.43, 0.40, 0.38]], "f")[rng.integers(0, 4, stones)] * rng.uniform(0.82, 1.14, (stones, 1))
    color = tone[a] * (1 + 0.17 * np.clip(grain, -2, 2))[..., None] * (0.82 + 0.36 * fbm(n, 6, 5))[..., None]
    green = smooth(0.50, 0.66, fbm(n, 5, 5)) * (0.45 + 0.55 * smooth(0.035, 0.008, edge))
    color = color * (1 - 0.55 * green[..., None]) + 0.55 * green[..., None] * np.array([0.25, 0.30, 0.15], "f")
    color = color * (1 - joint[..., None]) + joint[..., None] * moss * np.array([0.55, 0.66, 0.38], "f")
    height = 3.4 * smooth(0.002, 0.016, edge) + (1 - joint) * (0.30 * grain + 2.2 * fbm(n, 7, 4) + rng.uniform(-0.6, 0.6, stones)[a]) + joint * 0.8 * moss.mean(-1)
    gx, gy = (np.roll(height, -1, k) - np.roll(height, 1, k) for k in (1, 0))
    normal = np.stack([-gx, -gy, np.full_like(gx, 1.0)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    for short, pic in (("D", color), ("N", normal * 0.5 + 0.5)):
        Image.fromarray((np.clip(pic, 0, 1) * 255).astype("u1")).save(f"{OUT}/T_dlazba_{short}.png")


def clouds(n=1024):
    """R = tvar mraku, G = drobna struktura na okrajich"""
    big = fbm(n, 5, 7, 0.52)
    billow = 1 - np.abs(fbm(n, 11, 6, 0.55) * 2 - 1)
    shape, detail = 0.72 * big + 0.28 * billow, fbm(n, 28, 5, 0.6)
    pics = [(c - c.min()) / (c.max() - c.min()) for c in (shape, detail)]
    Image.fromarray((np.stack([*pics, pics[0] * 0], -1) * 255).astype("u1")).save(f"{OUT}/T_mraky.png")


if __name__ == "__main__":
    paving()
    clouds()
    check = np.asarray(Image.open(f"{OUT}/T_dlazba_N.png"), "f") / 127.5 - 1
    assert abs(np.linalg.norm(check, axis=-1).mean() - 1) < 0.02 and check[..., 2].min() > 0, "normala dlazby je vadna"
    print("hotovo")
