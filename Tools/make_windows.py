"""Nakresli vzhled oken: ram, listu s nazvem, tlacitka, policka a portret do Zdroje/Prevedeno/Panel.
python make_windows.py; do hry je nahraje make_hud.py. Rozmery jsou v bodech obrazovky Full HD a sirky okraju musi sedet s MetinStyle.h."""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from kresba import GOLD, emboss, mask_of, noise, paint

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Zdroje", "Prevedeno", "Panel")
random.seed(5)
IRON = [(0.0, (8, 6, 6)), (0.4, (44, 36, 32)), (0.7, (96, 80, 68)), (1.0, (190, 168, 142))]


def box(size, x0, y0, x1, y1, r=0):
    return mask_of(size, lambda d, k: d.rounded_rectangle([x0 * k, y0 * k, x1 * k - 1, y1 * k - 1], r * k, fill=255))


def edge(size, inset, width, r=0):
    w, h = size
    return ImageChops.subtract(box(size, inset, inset, w - inset, h - inset, r), box(size, inset + width, inset + width, w - inset - width, h - inset - width, max(0, r - width)))


def shade(size, top, bottom, alpha=255, grain=0.10):
    w, h = size
    y = np.linspace(0, 1, h)[:, None, None]
    rgb = np.array(top) * (1 - y) + np.array(bottom) * y
    rgb = rgb * (1 - grain / 2 + grain * np.asarray(noise(size, 2), "f")[..., None] / 255)
    return Image.fromarray(np.dstack([np.clip(np.broadcast_to(rgb, (h, w, 3)), 0, 255), np.full((h, w), float(alpha))]).astype("uint8"), "RGBA")


def corners(size, draw):
    """Totez kovani do vsech ctyr rohu"""
    one = mask_of(size, draw)
    both = ImageChops.lighter(one, one.transpose(Image.FLIP_LEFT_RIGHT))
    return ImageChops.lighter(both, both.transpose(Image.FLIP_TOP_BOTTOM))


def window():
    """128 x 128, okraj 44: temna deska, zelezny ram, zlata linka a kovani kanagu v rozich"""
    size = (128, 128)
    img = Image.new("RGBA", size)
    paint(img, box(size, 1, 1, 127, 127, 5), shade(size, (17, 13, 12), (17, 13, 12), 244, 0))
    emboss(img, edge(size, 1, 5, 5), 1.0, 4, IRON, 0)
    emboss(img, edge(size, 7, 1.6, 2), 0.6, 3, shadow=0)

    def fitting(d, k):
        d.polygon([(a * k, b * k) for a, b in ((1, 1), (40, 1), (34, 9), (24, 9), (19, 14), (14, 19), (9, 24), (9, 34), (1, 40))], fill=255)
        d.ellipse([11 * k, 11 * k, 20 * k, 20 * k], fill=255)
        for x, y, r in ((15.5, 15.5, 2.2), (29, 4.8, 1.5), (4.8, 29, 1.5)):
            d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=0)
    emboss(img, corners(size, fitting), 1.0, 5, shadow=0.6)
    return img


def curl(d, k, x, y, r, flip):
    """Zavinuty mrak na konci listy"""
    pts = []
    for i in range(70):
        a = i / 69 * math.pi * 3.1
        q = r * (1 - i / 82)
        pts.append(((x + flip * q * math.cos(a)) * k, (y - q * math.sin(a)) * k))
    d.line(pts, fill=255, width=round(1.9 * k), joint="curve")



def title():
    """200 x 40, okraje po stranach 60: cerveny lak se zlatym lemem"""
    size = (200, 40)
    img = Image.new("RGBA", size)
    plate = box(size, 0, 0, 200, 40, 3)
    paint(img, plate, shade(size, (122, 24, 16), (44, 8, 7), 255, 0))
    paint(img, box(size, 3, 3, 197, 13, 2), (255, 150, 110, 26))
    emboss(img, edge(size, 0, 2.4, 3), 0.8, 4, shadow=0)
    ends = mask_of(size, lambda d, k: (curl(d, k, 18, 18, 7.5, 1), curl(d, k, 182, 18, 7.5, -1)))
    emboss(img, ends, 0.6, 4, shadow=0.7)
    return img


def button(top, bottom, rim, glow=None):
    """64 x 48, okraj 18"""
    size = (64, 48)
    img = Image.new("RGBA", size)
    paint(img, box(size, 0, 0, 64, 48, 4), (4, 3, 3, 235))
    paint(img, box(size, 2, 2, 62, 46, 3), shade(size, top, bottom, 255, 0))
    paint(img, box(size, 4, 4, 60, 15, 2), (255, 235, 210, 18))
    if glow:
        paint(img, ImageChops.subtract(box(size, 3, 3, 61, 45, 3), box(size, 9, 9, 55, 39, 3).filter(ImageFilter.GaussianBlur(4))), (*glow, 130))
    emboss(img, edge(size, 1.4, 1.8, 3), 0.7, 4, rim, 0)
    emboss(img, corners(size, lambda d, k: d.polygon([(a * k, b * k) for a, b in ((1.4, 1.4), (13, 1.4), (9, 6), (6, 9), (1.4, 13))], fill=255)), 0.7, 4, rim, 0)
    return img


def inset(size, fill, r=2):
    """Prohlouben: tmavy horni okraj, svetlejsi spodni"""
    w, h = size
    img = Image.new("RGBA", size)
    paint(img, box(size, 0, 0, w, h, r), (104, 82, 58, 255))
    paint(img, box(size, 0, 0, w - 1, h - 1, r), (46, 35, 27, 255))
    paint(img, box(size, 1.5, 1.5, w - 1.5, h - 1.5, r), fill)
    paint(img, ImageChops.subtract(box(size, 1.5, 1.5, w - 1.5, h - 1.5, r), box(size, 5, 6, w - 3, h - 2, r).filter(ImageFilter.GaussianBlur(2.5))), (0, 0, 0, 150))
    return img


def cross(hot):
    """30 x 30 zavrit"""
    size = (30, 30)
    img = Image.new("RGBA", size)
    disc = mask_of(size, lambda d, k: d.ellipse([1 * k, 1 * k, 29 * k, 29 * k], fill=255))
    hole = mask_of(size, lambda d, k: d.ellipse([4 * k, 4 * k, 26 * k, 26 * k], fill=255))
    paint(img, disc, (190, 40, 24, 255) if hot else (26, 14, 12, 255))
    emboss(img, ImageChops.subtract(disc, hole), 0.8, 4, shadow=0)
    emboss(img, mask_of(size, lambda d, k: (d.line([10 * k, 10 * k, 20 * k, 20 * k], fill=255, width=round(2.8 * k)), d.line([20 * k, 10 * k, 10 * k, 20 * k], fill=255, width=round(2.8 * k)))), 0.6, 4, shadow=0.6)
    return img


def arrow(hot):
    """72 x 72 sipka doleva pod postavou"""
    size = (72, 72)
    img = Image.new("RGBA", size)
    m = mask_of(size, lambda d, k: d.polygon([(a * k, b * k) for a, b in ((8, 36), (46, 8), (40, 28), (64, 24), (56, 36), (64, 48), (40, 44), (46, 64))], fill=255))
    paint(img, m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3 if hot else 2)), (255, 120, 30, 255) if hot else (10, 4, 3, 230))
    emboss(img, m, 1.4, 5, shadow=0)
    paint(img, mask_of(size, lambda d, k: d.polygon([(a * k, b * k) for a, b in ((16, 36), (38, 20), (34, 32), (52, 30), (49, 36), (52, 42), (34, 40), (38, 52))], fill=255)), (190, 34, 20, 255) if hot else (112, 18, 12, 255))
    return img


def portrait(face, chosen):
    """112 x 112 ram s hrdinou, prazdny pro volne misto"""
    size = (112, 112)
    img = Image.new("RGBA", size)
    paint(img, box(size, 0, 0, 112, 112, 4), (12, 8, 7, 250))
    if face:
        paint(img, box(size, 5, 5, 107, 107, 2), face.convert("RGBA").resize(size, Image.LANCZOS) if chosen else Image.blend(face.convert("L").convert("RGBA").resize(size, Image.LANCZOS), Image.new("RGBA", size, (20, 14, 12, 255)), 0.45))
    else:
        paint(img, box(size, 5, 5, 107, 107, 2), shade(size, (30, 23, 20), (14, 10, 9), 255))
        emboss(img, mask_of(size, lambda d, k: (d.rounded_rectangle([53 * k, 36 * k, 59 * k, 76 * k], 2 * k, fill=255), d.rounded_rectangle([36 * k, 53 * k, 76 * k, 59 * k], 2 * k, fill=255))), 0.8, 4, [(0.0, (60, 44, 32)), (1.0, (170, 134, 90))], 0.6)
    if chosen:
        paint(img, ImageChops.subtract(box(size, 4, 4, 108, 108, 2), box(size, 16, 16, 96, 96, 4).filter(ImageFilter.GaussianBlur(7))), (255, 128, 30, 150))
    emboss(img, edge(size, 1, 4.5, 4), 1.0, 5, GOLD if chosen else IRON, 0.6)
    return img


def rule():
    """200 x 12, okraje 80: delici cara s kosoctvercem"""
    size = (200, 12)
    img = Image.new("RGBA", size)
    fade = np.clip(np.minimum(np.arange(200), 199 - np.arange(200)) / 70, 0, 1)
    line = Image.fromarray((np.broadcast_to(fade, (12, 200)) * 255).astype("uint8"))
    emboss(img, ImageChops.multiply(box(size, 0, 5, 200, 7), line), 0.5, 3, shadow=0)
    return img


shot = os.path.join(ROOT, "Saved", "PlayTest", "postavy.png")
source = os.path.join(ROOT, "Zdroje", "Prevedeno", "tvar_hrdiny.png")
if not os.path.exists(source):
    # oblicej z vlastniho snimku vyberu postav, ulozeny bokem, aby ho dalsi zkouska neprepsala
    Image.open(shot).convert("RGB").crop((1130, 135, 1300, 305)).save(source)
face = Image.open(source)

BROWN, RED = ((44, 34, 29), (16, 11, 10)), ((150, 30, 18), (62, 10, 8))
GOLD_RIM = [(0.0, (70, 36, 10)), (0.5, (196, 134, 50)), (1.0, (255, 236, 180))]
art = dict(
    Okno=window(), OknoLista=title(), OknoCara=rule(),
    Tlacitko=button(*BROWN, IRON), TlacitkoMys=button((74, 48, 32), (30, 17, 12), GOLD_RIM, (255, 140, 40)), TlacitkoStisk=button((20, 13, 11), (34, 24, 20), GOLD_RIM),
    TlacitkoCervene=button(*RED, GOLD_RIM), TlacitkoCerveneMys=button((206, 52, 26), (96, 16, 10), GOLD_RIM, (255, 170, 60)),
    Policko=inset((48, 48), (19, 15, 13, 245)), PolickoVybrane=inset((48, 48), (92, 48, 12, 250)), Udaj=inset((48, 32), (6, 5, 5, 235)),
    Krizek=cross(False), KrizekMys=cross(True),
    Vlevo=arrow(False), VlevoMys=arrow(True), Vpravo=arrow(False).transpose(Image.FLIP_LEFT_RIGHT), VpravoMys=arrow(True).transpose(Image.FLIP_LEFT_RIGHT),
    Portret=portrait(face, False), PortretVybrany=portrait(face, True), PortretVolny=portrait(None, False), PortretVolnyVybrany=portrait(None, True))
for name, img in art.items():
    img.save(os.path.join(OUT, name + ".png"))


def slice9(img, w, h, mx, my):
    """Stejne roztazeni, jake dela hra"""
    out = Image.new("RGBA", (w, h))
    sx, sy = (0, mx, img.width - mx, img.width), (0, my, img.height - my, img.height)
    dx, dy = (0, mx, w - mx, w), (0, my, h - my, h)
    for i in range(3):
        for j in range(3):
            if dx[i + 1] > dx[i] and dy[j + 1] > dy[j] and sx[i + 1] > sx[i] and sy[j + 1] > sy[j]:
                out.paste(img.crop((sx[i], sy[j], sx[i + 1], sy[j + 1])).resize((dx[i + 1] - dx[i], dy[j + 1] - dy[j]), Image.BILINEAR), (dx[i], dy[j]))
    return out


show = Image.new("RGBA", (1100, 620), (92, 104, 84, 255))
show.alpha_composite(slice9(art["Okno"], 520, 420, 44, 44), (30, 160))
show.alpha_composite(slice9(art["OknoLista"], 496, 40, 60, 19), (42, 172))
show.alpha_composite(art["Krizek"], (502, 177))
for i, n in enumerate(("PortretVybrany", "Portret", "PortretVolny", "PortretVolnyVybrany")):
    show.alpha_composite(art[n], (36 + 128 * i, 30))
for i in range(4):
    show.alpha_composite(slice9(art["Udaj"], 260, 36, 10, 10), (260, 230 + 44 * i))
show.alpha_composite(slice9(art["OknoCara"], 460, 12, 80, 5), (60, 412))
for i, n in enumerate(("Tlacitko", "TlacitkoMys", "TlacitkoStisk", "TlacitkoCervene", "TlacitkoCerveneMys")):
    show.alpha_composite(slice9(art[n], 300, 56, 18, 18), (600, 30 + 66 * i))
for i in range(5):
    show.alpha_composite(slice9(art["PolickoVybrane" if i == 2 else "Policko"], 56, 56, 10, 10), (600 + 58 * i, 380))
for i, n in enumerate(("Vlevo", "VlevoMys", "Vpravo", "VpravoMys", "KrizekMys")):
    show.alpha_composite(art[n], (600 + 80 * i, 460))
show.convert("RGB").save(os.path.join(OUT, "nahled_okna.png"))
print("okna hotova", len(art))
