"""Kdo jak vypada: spolecna cisla pro prepare_heads.py (tvar, vlasy, vousy), draw_heads.py (kuze) a make_heads.py (barvy).
Vsechno je v cm na hlave Greystone_Tough: oblicej kouka k -Y, x je bokem, z nahoru. Barvy jsou sRGB 0-255."""
try:
    import numpy as np
except ImportError:         # Python v Unrealu numpy nema, make_heads.py bere jen PEOPLE
    np = None

# cara vlasu: uhel od obliceje dozadu, vyska
LINE = [(0, 198.8), (18, 199.0), (30, 198.2), (42, 196.8), (52, 194.8), (60, 191.6), (66, 189.4), (71, 189.6), (75, 192.8), (90, 193.4), (104, 192.6), (112, 189.4), (122, 186.4), (145, 184.6), (180, 184.0)]
if np:
    LINE = np.array(LINE)

# presuny (x, y, z, dosah, dx, dy, dz), pro x > 0 plati zrcadlove i na druhe strane; tohle maji spolecne vsichni
JAPAN = [
    (0, -12.6, 190.4, 1.2, 0, 0.85, 0),         # nizsi koren nosu
    (0, -14.2, 188.0, 0.9, 0, 0.75, 0.05),      # mensi spicka
    (1.5, -12.6, 187.0, 0.75, 0.32, 0, 0),      # sirsi chripi
    (3.2, -12.2, 193.2, 1.3, 0, 0.85, 0.1),     # plossi nadocni oblouk
    (0, -12.6, 193.0, 1.0, 0, 0.35, 0),
    (3.6, -10.8, 189.2, 1.1, 0, -0.35, 0),      # plnejsi pod ocima, oko neni zapadle
    (5.7, -8.4, 188.4, 1.7, 0.35, -0.35, 0),    # licni kosti
    (6.4, -3.5, 181.8, 2.4, -0.7, 0, 0.25),     # uzsi celist
    (0, -12.5, 180.0, 1.9, 0, 0.6, 0.25),       # mensi brada
    (3.4, -10.9, 191.9, 0.75, 0, -0.3, -0.26),  # plnejsi horni vicko
    (2.2, -11.0, 191.2, 0.45, -0.02, -0.05, -0.12),
    (4.9, -9.7, 191.1, 0.6, 0, -0.05, 0.18),        # vnejsi koutek vys
]
OLD = [
    (4.9, -9.0, 185.0, 1.3, -0.35, 1.15, 0),    # propadle tvare
    (5.0, -7.8, 180.9, 1.3, 0.55, -0.35, -0.7), # povisla kuze u celisti
    (0, -14.3, 187.4, 0.9, 0, -0.35, -0.45),    # delsi nos
    (4.4, -10.5, 192.4, 0.8, 0, 0, -0.24),      # tezka vicka
    (3.4, -10.8, 189.1, 0.6, 0, -0.42, -0.15),  # vacky pod ocima
    (3.3, -11.0, 187.9, 0.55, 0, 0.34, 0),      # ryha pod vackem
    (3.5, -11.0, 186.2, 0.65, 0.1, -0.42, -0.2),# zahyb vedle ust
    (2.5, -12.0, 185.6, 0.45, 0, 0.36, 0),
    (6.8, -7.2, 192.4, 1.5, -0.75, 0.4, 0),     # propadle spanky
    (4.4, -11.2, 193.7, 0.9, 0, -0.35, -0.1),   # vystouple oboci
    (0, -12.7, 184.0, 0.9, 0, 0.35, 0),         # tenci rty
]

WHITE, GREY, BLACK = ((70, 66, 61), (216, 211, 202)), ((52, 50, 48), (150, 146, 140)), ((9, 8, 8), (30, 25, 22))
PEOPLE = dict(
    Starosta=dict(moves=OLD, skin=(176, 138, 112), age=0.8, wide=0.96, neck=0.80, ears=0.12, hair=WHITE, style="dozadu", ustup=1.6, uzel=(0, 6.0, 201.2), knot="drdol", brows=0.55, stubble=0.55, vousy=(34, 181.7, 2.9)),
    Lovec=dict(moves=[(6.0, -5.5, 184.0, 2.0, -0.45, 0, 0), (0, -13.4, 189.6, 0.8, 0, -0.2, 0), (4.6, -9.6, 185.4, 1.3, 0, 0.4, 0)], skin=(150, 106, 76), age=0.22, wide=0.95, neck=0.84, ears=0.0, hair=BLACK, style="dozadu", ustup=0.0, uzel=(0, 10.2, 193.0), knot="ohon", brows=1.2, stubble=0.7),
    Kovar=dict(moves=[(6.6, -4.0, 182.2, 2.4, 0.85, -0.2, -0.2), (0, -14.0, 187.8, 1.0, 0, -0.2, 0), (1.7, -12.4, 187.2, 0.8, 0.3, -0.1, 0), (3.0, -12.4, 193.0, 1.2, 0, -0.5, -0.15), (0, -11.0, 179.0, 1.8, 0, -0.5, -0.35)], skin=(158, 104, 72), age=0.45, wide=1.03, neck=0.98, ears=0.05, hair=((22, 20, 19), (74, 70, 66)), style="dozadu", ustup=0.5, uzel=(0, 6.5, 200.8), knot="stetka", brows=1.3, stubble=0.8, vousy=(76, 182.8, 3.1)),
    Mnich=dict(moves=[(4.8, -9.6, 185.2, 1.9, 0.5, -0.6, 0), (0, -10.5, 179.2, 2.0, 0, -0.35, -0.25), (3.4, -10.8, 191.8, 0.7, 0, -0.06, -0.14), (8.6, 0.4, 185.6, 0.9, 0.05, 0, -0.9), (5.6, -6.5, 182.0, 2.0, 0.6, 0, 0)], skin=(172, 130, 98), age=0.35, wide=1.02, neck=0.86, ears=0.1, hair=BLACK, style="holy", brows=0.8, stubble=0.0),
    Rybar=dict(moves=OLD[:9] + [(0, -14.4, 188.4, 1.2, 0, -0.55, 0), (0, -12.8, 184.6, 0.9, 0, -0.55, 0), (0, -12.0, 180.0, 1.7, 0, 0.6, 0.3)], skin=(156, 108, 80), age=0.78, wide=0.91, neck=0.72, ears=0.24, hair=GREY, style="strany", ustup=0.0, uzel=(0, -1.0, 206.0), knot=None, brows=0.7, stubble=0.9, vousy=(18, 180.3, 0)),
    Kupec=dict(moves=[(0, -12.6, 179.8, 1.6, 0, -0.5, -0.5), (6.0, -5.0, 183.0, 2.4, -0.6, 0, 0), (3.4, -10.9, 191.8, 0.7, 0, -0.05, -0.14), (5.0, -9.6, 191.1, 0.6, 0.05, 0, 0.16), (4.6, -10.0, 186.4, 1.3, 0.1, -0.35, 0.1)], skin=(180, 136, 104), age=0.3, wide=0.94, neck=0.78, ears=0.0, hair=BLACK, style="celo", ustup=0.0, uzel=(0, 6.6, 200.4), knot="conmage", brows=1.1, stubble=0.0, vousy=(14, 180.9, 2.6)),
    General=dict(moves=[(2.2, -12.4, 193.2, 0.9, -0.05, -0.3, -0.28), (6.4, -4.0, 182.2, 2.2, 0.5, 0, 0), (0, -13.6, 189.6, 0.9, 0, -0.35, 0)], skin=(172, 124, 92), age=0.45, wide=0.99, neck=0.96, ears=0.0, hair=((14, 13, 13), (66, 62, 58)), style="dozadu", ustup=0.6, uzel=(0, 6.4, 201.0), knot="stetka", brows=1.5, stubble=0.5, vousy=(28, 181.5, 2.9)),
    Duch=dict(moves=[(5.2, -9.0, 185.0, 1.6, 0.12, -0.25, 0), (6.2, -4.5, 182.5, 2.2, -0.4, 0, 0)], skin=(132, 126, 130), age=0.05, wide=0.95, neck=0.96, ears=0.0, hair=BLACK, style="dozadu", ustup=0.0, uzel=(0, 8.6, 198.4), knot="ohon", brows=1.0, stubble=0.0),
    Poustevnik=dict(moves=[(x, y, z, s, a * 1.25, b * 1.25, c * 1.25) for x, y, z, s, a, b, c in OLD] + [(3.3, -11.6, 193.0, 1.1, 0, -0.25, -0.1)], skin=(166, 126, 100), age=1.0, wide=0.94, neck=0.74, ears=0.26, hair=WHITE, style="strany", ustup=0.0, uzel=(0, -1.0, 206.0), knot=None, brows=0.5, stubble=0.6, vousy=(52, 182.4, 2.9)),
)


def step(lo, hi, x):
    k = np.clip((x - lo) / (hi - lo), 0, 1)
    return k * k * (3 - 2 * k)


def turn(p):
    """Uhel kolem hlavy ve stupnich: 0 oblicej, 180 zatylek"""
    return np.degrees(np.arctan2(np.abs(p[..., 0]), 0.5 - p[..., 1]))


def hair(p, who):
    """Kolik cm je bod uvnitr vlasu, zaporne je hola kuze"""
    look = PEOPLE[who]
    if look["style"] == "holy":
        return np.full(p.shape[:-1], -9.0, "f")
    a = turn(p)
    s = p[..., 2] - np.interp(a, LINE[:, 0], LINE[:, 1]) - look["ustup"] * step(60, 20, a)
    if look["style"] in ("celo", "strany"):
        rx, ry, cy = (5.4, 9.6, -5.2) if look["style"] == "celo" else (6.9, 11.0, -3.0)
        top = np.where(p[..., 2] > 193.5, np.hypot(p[..., 0] / rx, (p[..., 1] - cy) / ry) - 1, 1) * 6
        s = np.minimum(s, top)
    return s


def beard(p, who):
    """Jak moc je kuze zarostla (0-1), stejna mista osazuje prameny prepare_heads.py"""
    look = PEOPLE[who].get("vousy")
    if not look:
        return np.zeros(p.shape[:-1], "f")
    spread, top, reach = look
    x, z = np.abs(p[..., 0]), p[..., 2]
    a = np.degrees(np.arctan2(x, -3.0 - p[..., 1]))
    chin = step(spread + 5, spread - 5, a) * step(top + 1.0 + a * 0.03, top - 0.3 + a * 0.03, z) * step(175.5, 177.5, z) * step(4.0, 5.5, np.hypot(x, p[..., 1] + 3))
    lip = step(reach + 0.7, reach - 0.2, x) * step(0.62, 0.1, np.abs(z - (185.45 - x * 0.18))) * step(-9, -10, p[..., 1])
    return np.maximum(chin, lip)


def shape(p, who):
    """Posune body hlavy hrdiny do tvare postavy"""
    look = PEOPLE[who]
    q = p.copy()
    for x, y, z, reach, *d in JAPAN + look["moves"]:
        for side in ((1, -1) if x else (1,)):
            w = np.exp(-((p - (x * side, y, z)) ** 2).sum(-1) / (2 * reach * reach))
            q += w[..., None] * np.array((d[0] * side, d[1], d[2]))
    ear = np.exp(-((np.abs(p[..., 0]) - 8.6) ** 2 + (p[..., 1] - 0.4) ** 2 + (p[..., 2] - 188.7) ** 2) / 14) * step(7.3, 8.5, np.abs(p[..., 0]))
    q += (ear * look["ears"])[..., None] * np.stack([np.sign(p[..., 0]) * 3.0, p[..., 1] * 0.9, (p[..., 2] - 189.6)], -1)
    q[..., 0] *= 1 + (look["wide"] - 1) * step(176, 184, p[..., 2])
    # krk: jen valec kolem osy, brada zustane
    r = np.hypot(p[..., 0], p[..., 1] - 1)
    k = 1 + (look["neck"] - 1) * step(184, 177, p[..., 2]) * step(10.8, 8.0, r)
    q[..., 0] *= k
    q[..., 1] = 1.5 + (q[..., 1] - 1.5) * k
    if look["neck"] < 0.9:      # do limce kimona: ramena hrdiny by z nej trcela
        r = np.hypot(q[..., 0], q[..., 1] - 1.5)
        k = 1 - np.maximum(0, r - 6.0) * 0.8 / np.maximum(r, 1) * step(178, 175.5, p[..., 2])
        q[..., 0] *= k
        q[..., 1] = 1.5 + (q[..., 1] - 1.5) * k
    return q


if __name__ == "__main__":
    head = np.array([(3.4, -9.4, 191.1), (0, -14.2, 188.0), (0, 8, 176)], "f")
    for who in PEOPLE:
        moved = np.linalg.norm(shape(head, who) - head, axis=1)
        assert moved.max() < 4 and moved.min() > 0, (who, moved)
    assert hair(np.array([0, 2, 202.0]), "Lovec") > 0 > hair(np.array([0, -2, 202.0]), "Kupec")
    print("ok")
