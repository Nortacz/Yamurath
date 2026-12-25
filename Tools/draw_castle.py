"""Opakovatelne textury na hrad (barva + normala DX): 0 tasky, 1 omitka, 2 prkna, 3 kamenna zed. K tomu povrchy domu: tram, lak, keramika, kvadr, zlato, papir. Povrch je ze skutecnych fotek v Zdroje/PolyHaven a Zdroje/Prevedeno/Material (vyndane z modelu Japanese House),
pocita se jen rozlozeni tasek a kamenu. Vysledek jde do Zdroje/Prevedeno, model dela prepare_japan.py -- hrad."""
import sys

import numpy as np
from PIL import Image

from make_textures import OUT, ROOT, fbm, smooth

N = 2048
rng = np.random.default_rng(12)
V, U = np.meshgrid(*[np.arange(N, dtype="f") / N] * 2, indexing="ij")
PY, PX = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
GRAY = np.array([0.3, 0.59, 0.11], "f")


def photo(name, n=N, rock=False):
    path = f"{ROOT}/PolyHaven/{name}/{name}_diff_2k.jpg" if rock else f"{OUT}/Material/{name}"
    return np.asarray(Image.open(path).convert("RGB").resize((n, n), Image.LANCZOS), "f") / 255


def even(a, cells=8):
    """Srovna velke svetle a tmave skvrny fotky, aby se opakovani nepoznalo; prumer zustane"""
    small = Image.fromarray((np.clip(a, 0, 1) * 255).astype("u1")).resize((cells, cells), Image.BOX)
    big = np.asarray(small.resize(a.shape[1::-1], Image.BICUBIC), "f") / 255
    return a / np.maximum(big, 0.02) * a.mean((0, 1))


def grain(a):
    g = a @ GRAY
    return np.clip((g - g.mean()) / g.std(), -3, 3)


def crop(a, piece, count, turn=False):
    """Kazdy kus (cislo v piece) dostane vlastni nahodny vyrez fotky, nektere zrcadlove"""
    n = a.shape[0]
    dx, dy = rng.integers(0, n, count), rng.integers(0, n, count)
    sx, sy = rng.choice((-1, 1), count), rng.choice((-1, 1), count)
    x, y = PX * sx[piece] + dx[piece], PY * sy[piece] + dy[piece]
    swap = (rng.random(count) < 0.5)[piece] if turn else np.zeros(piece.shape, bool)
    return a[np.where(swap, x, y) % n, np.where(swap, y, x) % n]


def store(k, color, height, meters, extra=None):
    """height je v metrech, meters = kolik metru je jedno opakovani, extra = normala z fotky (OpenGL i DX se lisi znamenkem G)"""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * N / (2 * meters)
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * N / (2 * meters)
    if extra is not None:
        dx, dy = dx - extra[..., 0] / np.maximum(extra[..., 2], 0.2), dy - extra[..., 1] / np.maximum(extra[..., 2], 0.2)
    n = np.stack([-dx, -dy, np.ones_like(dx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    for short, a in (("D", color), ("N", n * 0.5 + 0.5)):
        Image.fromarray((np.clip(a, 0, 1) * 255).astype("u1")).save(f"{OUT}/T_{k if isinstance(k, str) else f'hrad{k}'}_{short}.png")


def tiles():
    """Sest rad oblych tasek na 2,1 m, v rade sedm tasek pres sebe; dole na obrazku je dolni okraj strechy"""
    column = (U * 6).astype(int)
    u = (U * 6) % 1
    rib = np.sqrt(np.clip(1 - ((u - 0.5) / 0.24) ** 2, 0, 1))
    row = np.where(rib > 0, column * 2 + 1, (np.floor(U * 6 + 0.5).astype(int) % 6) * 2)     # korytko lezi pres hranici dvou sloupcu
    # rady nejsou srovnane podle pravitka
    run = (1 - V) * 7 + rng.uniform(-0.09, 0.09, 12)[row] + 0.35 * (rib > 0) + 0.02 * (fbm(N, 12, 3) - 0.5)
    course, v = np.floor(run).astype(int) % 7, run % 1
    piece = row * 7 + course
    concrete, rock = even(photo("Concrete Bare_BaseColor.jpg")), even(photo("cliff_side", rock=True))
    g = 0.65 * grain(crop(concrete, piece, 84)) + 0.35 * grain(crop(rock, piece, 84, True))
    lean = rng.uniform(-0.012, 0.012, 84)[piece] * (u - 0.5)
    height = np.where(rib > 0, 0.055 * rib + 0.02, 0.018 * np.clip(((np.abs(u - 0.5) - 0.5) / 0.26) ** 2, 0, 1)) + 0.020 * (1 - v) + lean + 0.0009 * g
    tone = rng.uniform(0.88, 1.10, 84)[piece] * rng.choice((1.0, 1.0, 1.0, 1.0, 1.13, 0.88), 84)[piece]
    hue = np.array([[0.375, 0.383, 0.393], [0.368, 0.382, 0.400], [0.385, 0.383, 0.378], [0.362, 0.370, 0.380]], "f")[rng.integers(0, 4, 84)][piece]
    seam = 0.42 + 0.58 * smooth(0.0, 0.05, v) * smooth(0.0, 0.035, np.abs(np.abs(u - 0.5) - 0.24))
    worn = 1 + 0.20 * smooth(0.16, 0.03, v) * smooth(0.0, 0.05, v)                      # odrena spodni hrana
    # voda stekala korytkem mezi oblymi radami a nechala tam spinu
    streak = fbm(N, 26, 4)[(PY // 14) % N, PX]
    dirt = np.where(rib > 0, 1.08, 0.62 + 0.30 * streak) * (0.80 + 0.40 * fbm(N, 5, 6))
    c = hue * (tone * seam * worn * dirt * (1 + 0.16 * g))[..., None]
    lichen = smooth(0.66, 0.74, fbm(N, 70, 3)) * smooth(0.45, 0.70, fbm(N, 7, 4))
    c = c * (1 - 0.6 * lichen[..., None]) + np.array([0.52, 0.53, 0.46]) * 0.6 * lichen[..., None]
    store(0, c, height, 2.1)


def plaster():
    """Bila omitka se skutecnym povrchem a slabymi stopami po desti, 4 m"""
    p, n = photo("Plaster_basecolor.jpg"), photo("Plaster_normal.jpg") * 2 - 1
    g = grain(even(p, 5))
    rain = fbm(N, 40, 4)[(PY // 40) % N, PX]
    c = np.array([0.80, 0.775, 0.72]) * ((1 + 0.055 * g) * (0.90 + 0.10 * rain) * (0.92 + 0.14 * fbm(N, 4, 6)))[..., None]
    store(1, c, 0.002 * fbm(N, 6, 4), 4.0, n * (0.8, 0.8, 1))


def boards():
    """Prkna z fotky postavena svisle, sest na 2 m; kazda polovina je z jineho mista fotky"""
    d, n = np.rot90(photo("wood-90_diffuse.jpg")), np.rot90(photo("wood-90_normal.jpg") * 2 - 1)
    n = np.stack([n[..., 1], -n[..., 0], n[..., 2]], -1)                                # otocena normala musi otocit i smer
    x = (PX * 2) % N
    y = (PY * 2 + np.where(PX < N // 2, 0, 777)) % N
    y = np.where(PX < N // 2, y, N - 1 - y)
    c, m = d[y, x], n[y, x].copy()
    m[..., 1] *= np.where(PX < N // 2, 1, -1)
    c = c * (0.86 + 0.28 * fbm(N, 5, 5))[..., None] * np.array([0.98, 0.93, 0.90])
    # dole od zeme vyblednou a zesednou
    gray = 0.35 * fbm(N, 9, 5)[..., None]
    store(2, c * (1 - gray) + (c @ GRAY)[..., None] * 1.1 * gray, np.zeros((N, N), "f"), 2.0, m)


def stones():
    """Zed z velkych lamanych kvadru v nerovnych radach, 6 m; kazdy kamen ma vlastni kus skutecne skaly a sedi tesne na sousedech"""
    seeds, rows = [], 9
    for r in range(rows):
        x, start = rng.random() * 0.1, len(seeds)
        while x < 0.97:
            w = rng.uniform(0.09, 0.20)
            seeds.append((x + w / 2, (r + 0.5 + rng.uniform(-0.16, 0.16)) / rows, w))
            x += w
    p = np.array(seeds, "f")
    count = len(p)
    wrap = lambda d: d - np.round(d)
    x, y = U + 0.016 * (fbm(N, 8, 4) - 0.5) + 0.004 * (fbm(N, 40, 3) - 0.5), V + 0.016 * (fbm(N, 8, 4) - 0.5) + 0.004 * (fbm(N, 40, 3) - 0.5)
    first, second, a = np.full((N, N), 9.0, "f"), np.full((N, N), 9.0, "f"), np.zeros((N, N), "i2")
    for k, (px, py, w) in enumerate(p):
        dx, dy = np.abs(wrap(x - px)) / (w / 0.14), np.abs(wrap(y - py)) * 1.32          # sirsi kamen ma sirsi pole
        d = (dx ** 5 + dy ** 5) ** 0.2                                                  # hranate bunky misto vcelich plastvi
        nearer = d < first
        second = np.where(nearer, first, np.minimum(second, d))
        first, a = np.where(nearer, d, first), np.where(nearer, k, a)
    edge = (second - first) / 2 + 0.0016 * (fbm(N, 60, 3) - 0.5)
    rocks = [even(photo("cliff_side", 1024, True)), np.rot90(even(photo("rocky_trail", 1024, True), 5)), even(photo("Concrete Bare_BaseColor.jpg", 1024))]
    look = rng.choice(3, count, p=(0.65, 0.2, 0.15))[a]
    pics = [crop(r, a, count, True) for r in rocks]
    g = np.choose(look, [grain(q) for q in pics])
    tone = np.array([[0.56, 0.52, 0.45], [0.52, 0.50, 0.46], [0.60, 0.54, 0.44], [0.47, 0.465, 0.45], [0.53, 0.507, 0.47]], "f")[rng.integers(0, 5, count)] * rng.uniform(0.80, 1.14, (count, 1)).astype("f")
    joint = smooth(0.0036, 0.0006, edge)
    round_ = smooth(0.0, 0.016, edge)
    c = tone[a] * ((1 + 0.17 * g) * (0.78 + 0.42 * fbm(N, 6, 6)) * (0.86 + 0.14 * round_))[..., None]
    # zatekliny a mech drzi hlavne ve sparach
    green = smooth(0.52, 0.72, fbm(N, 7, 5)) * (0.25 + 0.75 * smooth(0.012, 0.0, edge)) * (0.6 + 0.4 * np.clip(-g, 0, 1))
    c = c * (1 - 0.6 * green[..., None]) + np.array([0.29, 0.31, 0.19]) * 0.6 * green[..., None]
    c = c * (1 - joint[..., None] * 0.72) + np.array([0.16, 0.14, 0.11]) * 0.72 * joint[..., None]
    tilt = rng.normal(0, 0.16, (2, count)).astype("f")
    height = 0.055 * np.sqrt(round_) + tilt[0][a] * wrap(x - p[a, 0]) * 1.2 + tilt[1][a] * wrap(y - p[a, 1]) * 1.2 + 0.006 * g + 0.02 * (fbm(N, 16, 4) - 0.5) - 0.012 * joint
    store(3, c, height, 6.0)


def clean(a):
    """Fotka betonu ma po osmine carky od bedneni, na male kusy se nehodi: prekryje je sousednim povrchem"""
    line = np.abs((np.arange(N) + N // 16) % (N // 8) - N // 16) < 9
    a = np.where(line[None, :, None], np.roll(a, 24, 1), a)
    return np.where(line[:, None, None], np.roll(a, 24, 0), a)


def materials():
    """Povrchy domu, svatyne a pagody; odstin dreva a tasek dava az barva v materialu ve hre. Leta dreva bezi svisle."""
    upright = lambda a: np.rot90(a).copy()
    wood, plank = grain(even(upright(photo("wood-diffuse_122.jpg")), 6)), grain(even(upright(photo("wood-90_diffuse.jpg")), 6))
    concrete, plaster_, rock = grain(even(clean(photo("Concrete Bare_BaseColor.jpg")))), grain(even(photo("Plaster_basecolor.jpg"), 5)), grain(even(photo("cliff_side", rock=True), 10))
    fibre = grain(np.repeat(upright(photo("wood-90_diffuse.jpg")).mean(-1, keepdims=True), 3, 2) - fbm(N, 6, 4)[..., None] * 0.2)
    # tesane tramy: jemna vlakna, trhliny podel let, misty osahane a svetlejsi
    crack = smooth(0.80, 0.90, fbm(N, 40, 4)[(PY // 22) % N, PX]) * smooth(0.45, 0.65, fbm(N, 5, 4))
    tone = 0.50 * (1 + 0.20 * wood + 0.07 * fibre) * (0.84 + 0.32 * fbm(N, 4, 6)) * (1 - 0.55 * crack)
    store("tram", np.repeat(tone[..., None], 3, 2) * np.array([1.03, 1.0, 0.95]), 0.0011 * wood + 0.0004 * fibre - 0.003 * crack, 1.6)
    # rumelkovy lak: pod nim je znat drevo, barva misty vybledla a v ryhach oprysky az na drevo
    worn = smooth(0.60, 0.68, fbm(N, 14, 6) + 0.05 * wood) * smooth(0.50, 0.66, fbm(N, 3, 4))
    red = np.array([0.58, 0.095, 0.058]) * ((1 + 0.055 * wood + 0.02 * fibre) * (0.84 + 0.30 * fbm(N, 5, 6)))[..., None]
    red = red + np.array([0.10, 0.10, 0.08]) * smooth(0.55, 0.8, fbm(N, 7, 5))[..., None] * 0.6
    grime = smooth(0.55, 0.80, fbm(N, 26, 4)[(PY // 16) % N, PX])[..., None] * 0.30
    store("lak", (red * (1 - worn[..., None]) + np.array([0.33, 0.235, 0.175]) * (1 + 0.22 * wood)[..., None] * worn[..., None]) * (1 - grime), 0.0005 * wood * (1 + worn) - 0.0005 * worn, 2.0)
    # palena hlina strech: zrnity povrch, svetlejsi skvrny a sucha lisejnikova mapa
    lichen = smooth(0.62, 0.70, fbm(N, 60, 3) * 0.6 + fbm(N, 14, 4) * 0.4) * 0.75
    clay = 0.40 * (1 + 0.13 * concrete + 0.10 * rock) * (0.78 + 0.44 * fbm(N, 9, 6))
    clay = clay[..., None] * np.array([0.965, 1.0, 1.045])
    store("keramika", clay * (1 - 0.55 * lichen[..., None]) + np.array([0.56, 0.57, 0.48]) * 0.55 * lichen[..., None], 0.0007 * concrete + 0.0009 * rock + 0.0012 * lichen, 1.6)
    # tesany kamen podstavcu a schodu
    moss = smooth(0.60, 0.78, fbm(N, 8, 6))[..., None] * 0.45
    stone = np.array([0.555, 0.54, 0.50]) * ((1 + 0.13 * rock + 0.10 * concrete) * (0.80 + 0.40 * fbm(N, 6, 6)))[..., None]
    store("kvadr", stone * (1 - moss) + np.array([0.30, 0.33, 0.19]) * (1 + 0.2 * rock)[..., None] * moss, 0.0030 * rock + 0.0012 * concrete, 2.5)
    # zlacene kovani: drobne dulky a tmavsi patina
    patina = smooth(0.40, 0.95, fbm(N, 40, 5))[..., None]
    store("zlato", np.array([0.84, 0.60, 0.27]) * (1 + 0.05 * plaster_)[..., None] * (1 - 0.16 * patina * np.array([0.8, 1.0, 1.3])), 0.0006 * plaster_ + 0.001 * fbm(N, 30, 3), 1.0)
    # kroucene lano ze slamy: prameny bezi sikmo, mezi nimi hluboke ryhy
    turn = (PX * 6 + PY * 5) / N
    ridge = np.abs(np.sin(np.pi * turn)) ** 0.6
    straw = fbm(N, 60, 3)[(PX * 48 + PY * 40) % N, (PY // 6 - PX // 9) % N] - 0.5
    store("lano", np.array([0.60, 0.47, 0.27]) * ((0.42 + 0.62 * ridge) * (1 + 0.55 * straw) * (0.86 + 0.28 * fbm(N, 5, 5)))[..., None], 0.006 * ridge + 0.0022 * straw, 0.5)
    # papir v oknech: dlouha vlakna
    fibres = np.clip(fbm(N, 90, 3)[PY, (PX // 7) % N] - 0.5, 0, 1) + np.clip(fbm(N, 90, 3)[(PY // 7) % N, PX] - 0.5, 0, 1)
    store("papir", np.array([0.93, 0.87, 0.73]) * (0.93 + 0.25 * fibres * 0.5 + 0.06 * fbm(N, 6, 5))[..., None], 0.0003 * fibres, 1.0)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("tiles", "plaster", "boards", "stones", "materials"):
        rng = np.random.default_rng(12)
        globals()[name]()
