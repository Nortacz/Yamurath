"""Nakresli logo hry, obrazek pri spousteni a ikonu programu. Nazev bere z Config/DefaultGame.ini (ProjectDisplayedTitle).
python make_title.py; logo pak do hry nahraje make_items.py"""
import os
import random
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from kresba import FONTS, gold, paint, petal, rough

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Zdroje", "Prevedeno", "Uvod")
KANJI = "夜夢羅"  # ozdoba, cte se ya-mu-ra (noc, sen, zavoj); pri zmene nazvu zmenit taky
W, H = 1000, 460
random.seed(7)

title = re.search(r'ProjectDisplayedTitle=NSLOCTEXT\("[^"]*", "[^"]*", "([^"]+)"\)', open(os.path.join(ROOT, "Config", "DefaultGame.ini"), encoding="utf-8").read()).group(1)


def logo():
    img = Image.new("RGBA", (W, H))
    sun = Image.new("L", (W, H))
    ImageDraw.Draw(sun).ellipse((36, 26, 396, 386), fill=255)
    paint(img, sun.filter(ImageFilter.GaussianBlur(26)), (150, 14, 10, 90))
    paint(img, rough(sun, 5, 5), (176, 22, 16, 245))
    kanji = Image.new("L", (W, H))
    d = ImageDraw.Draw(kanji)
    font = ImageFont.truetype(FONTS + "YuGothB.ttc", 104)
    for i, char in enumerate(KANJI):
        d.text((W - 74, 72 + i * 112), char, font=font, fill=255, anchor="mm")
    paint(img, ImageChops.offset(kanji, 3, 4).filter(ImageFilter.GaussianBlur(5)), (0, 0, 0, 220))
    paint(img, rough(kanji, 3, 1.0), (250, 226, 176, 235))

    size = 250
    while True:
        font = ImageFont.truetype(FONTS + "palab.ttf", size)
        box = font.getbbox(title, anchor="ls")
        if box[2] - box[0] < W - 200:
            break
        size -= 2
    text = Image.new("L", (W, H))
    ImageDraw.Draw(text).text((50, 296), title, font=font, fill=255, anchor="ls")
    top, bottom = 296 + box[1], 296 + box[3]
    paint(img, ImageChops.offset(text, 5, 7).filter(ImageFilter.GaussianBlur(7)), (0, 0, 0, 255))
    paint(img, text.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1)), (38, 14, 4, 255))
    fill = Image.new("RGBA", (W, H), (150, 84, 22, 255))
    fill.paste(gold((W, bottom - top)), (0, top))
    # svetla hrana shora dela z pismen kov
    shine = ImageChops.subtract(text, ImageChops.offset(text, 0, 3)).filter(ImageFilter.GaussianBlur(0.8))
    paint(img, text, fill)
    paint(img, shine, (255, 252, 235, 190))
    line = Image.new("L", (W, H))
    ImageDraw.Draw(line).polygon([(50, 352), (500, 347), (W - 40, 351), (500, 355)], fill=255)
    paint(img, line, (226, 170, 80, 255))
    for x, y, s, r in ((436, 60, 22, 20), (528, 104, 15, 75), (640, 48, 18, -30), (742, 92, 13, 130), (70, 404, 17, -60), (318, 414, 20, 15), (596, 402, 14, 100), (806, 392, 18, -20)):
        petal(img, x, y, s, r, (255, random.randint(176, 206), random.randint(198, 220), 235))
    return img


art = logo()
art.save(os.path.join(OUT, "Logo.png"))

photo = os.path.join(ROOT, "Saved", "PlayTest", "uvod_pozadi.png")
if os.path.exists(photo):
    # obrazek, ktery Windows ukazou hned po dvojkliku, nez se nacte svet
    back = Image.open(photo).convert("RGB").resize((960, 540), Image.LANCZOS).convert("RGBA")
    shade = Image.linear_gradient("L").rotate(90).resize(back.size).point(lambda v: v * 170 // 255)
    paint(back, shade, (4, 3, 6, 255))
    small = art.resize((560, 560 * H // W), Image.LANCZOS)
    back.alpha_composite(small, (28, 110))
    splash = os.path.join(ROOT, "Content", "Splash")
    os.makedirs(splash, exist_ok=True)
    back.convert("RGB").save(os.path.join(splash, "Splash.bmp"))

icon = Image.new("RGBA", (256, 256))
disc = Image.new("L", icon.size)
ImageDraw.Draw(disc).ellipse((8, 8, 248, 248), fill=255)
paint(icon, disc, (168, 20, 14, 255))
sword = Image.open(os.path.join(ROOT, "Zdroje", "Prevedeno", "Ikony", "Moon.png")).convert("RGBA")
sword = sword.resize((sword.width * 300 // sword.height, 300), Image.LANCZOS).rotate(-45, Image.BICUBIC, expand=True)
at = ((256 - sword.width) // 2, (256 - sword.height) // 2)
layer = Image.new("RGBA", icon.size)
layer.paste(sword, at)
paint(icon, layer.getchannel("A").filter(ImageFilter.GaussianBlur(5)), (0, 0, 0, 200))
icon.alpha_composite(layer)
folder = os.path.join(ROOT, "Build", "Windows")
os.makedirs(folder, exist_ok=True)
icon.save(os.path.join(folder, "Application.ico"), sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
icon.save(os.path.join(OUT, "Ikona.png"))
print("logo pro", title)
