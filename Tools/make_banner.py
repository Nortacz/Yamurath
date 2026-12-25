"""Uvodni obrazek stranky na GitHubu: logo hry na zaberu z filmu. python make_banner.py [zaber] [snimek] [vystup.jpg]"""
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
shot, frame, target = (sys.argv[1:] + ["bambus", "20", os.path.join(ROOT, "Snimky", "uvod.jpg")][len(sys.argv) - 1:])[:3]
img = Image.open(os.path.join(ROOT, "Saved", "Film", shot, f"{int(frame):04d}.png")).convert("RGB")
w = img.width
h = round(w / 2.1)
top = (img.height - h) // 2
img = img.crop((0, top, w, top + h)).filter(ImageFilter.GaussianBlur(w / 1100))   # les je jen pozadi, ostre ma byt logo
img = ImageEnhance.Brightness(img).enhance(1.0)
shade = Image.new("L", img.size)
ImageDraw.Draw(shade).ellipse((w * 0.16, h * 0.08, w * 0.84, h * 0.92), fill=120)
img.paste((6, 10, 6), (0, 0), shade.filter(ImageFilter.GaussianBlur(w / 14)))
logo = Image.open(os.path.join(ROOT, "Zdroje", "Prevedeno", "Uvod", "Logo.png")).convert("RGBA")
logo = logo.crop(logo.getbbox())
logo = logo.resize((round(w * 0.56), round(w * 0.56 * logo.height / logo.width)), Image.LANCZOS)
img.paste(logo, ((w - logo.width) // 2, (h - logo.height) // 2), logo)
img.resize((1680, 800), Image.LANCZOS).save(target, quality=90, optimize=True)
