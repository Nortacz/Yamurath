"""Z fotek v Saved/Ikony (test Ikony.Vyfotit) udela obrazky do inventare: orez, zmenseni, tmavy obrys. Obycejny Python s Pillow."""
import os

from PIL import Image, ImageChops, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(ROOT, "Saved", "Ikony"), os.path.join(ROOT, "Zdroje", "Prevedeno", "Ikony")
CELL = 96
SWORDS, BODIES, BOOTS = ("Novice", "Moon", "Greatsword"), ("Knight", "Radiant", "Tiger", "Lion", "Dragon"), ("LeatherBoots", "IronBoots", "DragonBoots")

os.makedirs(OUT, exist_ok=True)
for file in sorted(os.listdir(SRC)):
    name = file[:-4]
    im = Image.open(os.path.join(SRC, file)).convert("RGBA")
    if name in BOOTS:
        # lytko se nahore ztrati do ztracena misto rovneho rezu
        top, bottom = im.getbbox()[1], im.getbbox()[3]
        cut = top + int((bottom - top) * 0.3)
        fade = Image.new("L", im.size, 255)
        for y in range(im.height):
            fade.paste(max(0, min(255, int((y - cut) / ((bottom - top) * 0.16) * 255))), (0, y, im.width, y + 1))
        im.putalpha(ImageChops.multiply(im.getchannel("A"), fade))
    im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 20 else 0).getbbox())
    # barva pod pruhlednym okrajem je cerna, bez premultiplikace by pri zmenseni vznikl tmavy lem
    tall = 3 if name in SWORDS else 2 if name in BODIES else 1
    w, h = CELL - 10, CELL * tall - 10
    k = min(w / im.width, h / im.height)
    if name in SWORDS:
        k = min(h / im.height, 1.6 * w / im.width)
    im = im.convert("RGBa").resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS).convert("RGBA")
    # fotka bez okoli je svetlejsi nez hra, ztmavit stredni tony a pridat barvu
    rgb = ImageEnhance.Color(im.convert("RGB").point(lambda v: round(255 * (v / 255) ** 1.7))).enhance(1.35).filter(ImageFilter.UnsharpMask(1, 80, 2))
    icon = Image.new("RGBA", (CELL, CELL * tall))
    at = ((icon.width - im.width) // 2, (icon.height - im.height) // 2)
    mask = Image.new("L", icon.size)
    mask.paste(im.getchannel("A"), at)
    # tmavy obrys oddeli vec od policka
    icon.putalpha(mask.filter(ImageFilter.GaussianBlur(2.5)).point(lambda a: min(255, a * 2)))
    color = Image.new("RGB", icon.size)
    color.paste(rgb, at)
    icon = Image.alpha_composite(icon, Image.merge("RGBA", (*color.split(), mask)))
    icon.save(os.path.join(OUT, name + ".png"))
    print(name, icon.size, round(sum(mask.histogram()[128:]) / (CELL * CELL * tall) * 100), "% policka")
