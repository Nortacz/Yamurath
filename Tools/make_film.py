"""Slozi upoutavku ze zaberu, ktere natocil test Yamurath.World.Film: strih na doby hudby, hudba, hlasy, zvuky z hry, titulky a logo.
python make_film.py zaznam_z_testu.log cesky.mp4 anglicky.mp4; rozliseni urci zabery, hudba je cela spocitana tady, zadna cizi nahravka"""
import os
import re
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from make_sounds import INSEN, SR, choir, flute, hall, hump, pluck, slash, spread, steel, taiko

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READY = os.path.join(ROOT, "Zdroje", "Prevedeno")
FILM = os.path.join(ROOT, "Saved", "Film")
BEAT = 25 / 30
BAR_H = 138                                  # cerne pruhy filmoveho formatu, titulky jsou ve spodnim; miry plati pro 1080 radku
# (zaber, veta, od, do ve vete, o kolik drive nez zaber zazni, titulky cesky a anglicky)
LINES = [
    ("usvit", "Vlci_Nabidka", 0.0, 2.5, -3.0, [(0.0, 2.6, "Vítej v Yamurathu, poutníku.", "Welcome to Yamurath, traveller.")]),
    ("starosta", "Vlci_Nabidka", 3.0, 8.05, 0.0, [(0.0, 5.0, "Od té noci, kdy z nebe spadly kameny, chodí vlci až k prvním domům.", "Since the night the stones fell, wolves come right up to the first houses.")]),
    ("mnich", "Pagoda_Dik", 1.9, 8.85, 2.2, [(0.0, 1.9, "Ve svitcích stojí:", "The scrolls say:"), (2.3, 6.9, "Až bude nebe plakat kámen, přijde bojovník.", "When the sky weeps stone, a warrior will come.")]),
    ("general", "Skreti_Nabidka", 2.75, 7.35, 0.0, [(0.0, 2.3, "Tohle jsou všichni vojáci, co mi zbyli.", "These are all the soldiers I have left."), (2.6, 4.9, "Na severu se sbírají skřeti.", "Orcs are gathering in the north.")]),
    ("duch", "Mrtvi_Dik", 0.0, 2.1, -0.5, [(0.0, 2.3, "Ty mě… vidíš?", "You can… see me?")]),
    ("poustevnik", "Zkouska_Dik", 6.0, 12.45, 1.7, [(0.0, 2.0, "Kameny budou padat dál.", "The stones will keep falling."), (2.2, 5.1, "Ale země má strážce.", "But the land has its guardian."), (5.3, 6.9, "Tebe.", "You.")]),
]
GRADE = {"jezero": "eq=gamma=0.84:contrast=1.05:saturation=0.9", "vodopad": "eq=gamma=0.92:saturation=0.92"}   # presvicena trava na slunci
TITLE = ("konec", 3.4)                       # logo: zaber a vterina v nem


def load(path):
    with wave.open(path) as f:
        assert f.getsampwidth() == 2, path
        x = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float).reshape(-1, f.getnchannels()).T / 32768
        rate = f.getframerate()
    x = x if len(x) == 2 else np.repeat(x, 2, 0)
    n = int(x.shape[1] * SR / rate)
    return np.stack([np.interp(np.arange(n) * rate / SR, np.arange(x.shape[1]), c) for c in x])


def smooth(x, sec):
    """Klouzavy prumer pres sec vterin"""
    n = int(sec * SR)
    total = np.cumsum(np.concatenate([np.zeros(n // 2 + 1), x, np.zeros(n - n // 2)]))
    return ((total[n:] - total[:-n]) / n)[: len(x)]


def put(y, at, x, gain=1.0):
    i = int(at * SR)
    if i < 0:
        x, i = x[:, -i:], 0
    x = x[:, : max(0, y.shape[1] - i)]
    y[:, i:i + x.shape[1]] += gain * x


def score(start, end, beats):
    """Hudba: ticho s kotem, od hrdiny bubny, u bran klid a na konci uder s logem"""
    tone = lambda k: INSEN[k % 5] * 2 ** (k // 5)
    fight, calm = start["hrdina"], start["brany"]
    parts = []
    add = lambda beat, gain, pan, x: parts.append((beat * BEAT, gain, pan, x))
    # tichy zacatek a brany: struny, fletna a hluboky ton
    for b, k in ((0, 0), (2, 5), (3, 7), (4, 8), (6, 7), (8, 3), (10, 8), (11, 7), (12, 5), (14, 6), (16, 0), (17, 7), (18, 8), (19, 10), (20, 9), (22, 7), (24, 3), (26, 5), (27, 6), (28, 8), (30, 5), (31, 7), (32, 10), (33, 8), (34, 7)):
        add(b + 0.02, 0.5, 0.35 + 0.05 * (k % 6), pluck(tone(k), 4.5, 0.45))
    for b, k, n in ((5, 8, 3), (13, 10, 2.5), (20.5, 12, 3), (calm, 10, 3), (calm + 3, 8, 3), (calm + 6, 7, 5)):
        add(b, 0.2, 0.55, flute(tone(k), n * BEAT))
    for b in np.arange(0, fight, 8):
        add(b, 0.10, 0.5, choir((73.4, 110.0, 146.8), 8.5 * BEAT) * hump(8.5 * BEAT, 0.5))
    # nabeh pred bubny
    for i in range(16):
        add(fight - 4 + i * 0.25, 0.1 + 0.045 * i, 0.3 + 0.4 * (i % 2), taiko(88, 0.4, 2.2))
    rise = 4 * BEAT
    add(fight - 4, 0.4, (0.1, 0.9), slash(rise, 200, 5000, 0.93))
    # boj: tezke bubny na doby, male mezi ne, koto drzi rytmus
    for b in range(fight, calm):
        soft = start["general"] <= b < end["general"] or start["duch"] <= b < end["duch"]
        step, k = (b - fight) % 8, 0.45 if soft else 1.0
        if step in (0, 3, 4) or (step == 6 and not soft):
            add(b, 1.15 * k, 0.5, taiko(46, 1.4, 3))
        if step in (2, 5, 7) and not soft:
            add(b + 0.5, 0.8, 0.42, taiko(58, 1.0, 2.8))
        for j in range(4):
            if not soft or j == 0:
                add(b + j / 4, (0.34 if j == 0 else 0.2) * k, 0.72 if j % 2 else 0.28, taiko(128, 0.22, 2))
        for j, up in enumerate((0, 7) if soft else (0, 7, 5, 8)):
            root = (0, 0, 1, 1, 0, 0, 4, 1)[(b - fight) // 4 % 8]
            add(b + j / (2 if soft else 4), 0.36, 0.3 + 0.12 * j, pluck(tone(root + up), 1.2, 0.75))
        if step % 4 == 0:
            chord = ((73.4, 110.0, 146.8, 220.0), (77.8, 116.5, 155.6, 233.1), (98.0, 146.8, 196.0, 293.7), (77.8, 155.6, 196.0, 311.1))[(b - fight) // 4 % 4]
            add(b, 0.15 * (0.6 if soft else 1), 0.4, choir(chord, 4.4 * BEAT) * hump(4.4 * BEAT, 0.35))
            add(b, 0.13, 0.6, choir(tuple(f * 2.006 for f in chord[1:]), 4.4 * BEAT) * hump(4.4 * BEAT, 0.35))
    for name, b in start.items():
        if fight <= b < calm:
            add(b, 0.22, 0.5, steel(587.3, 2.2, 1.7))
            add(b, 0.7, 0.5, taiko(38, 1.8, 3.4))
    add(calm, 1.0, 0.5, taiko(36, 2.4, 3.4))
    for b in range(calm + 2, int(start[TITLE[0]]) + 1, 2):
        add(b, 0.45, 0.5, taiko(44, 1.2, 1.8))
        add(b + 0.35, 0.3, 0.5, taiko(44, 1.0, 1.8))
    # logo
    at = start[TITLE[0]] + TITLE[1] / BEAT
    add(at - 2.4, 0.5, (0.9, 0.1), slash(2.4 * BEAT, 200, 5200, 0.95))
    add(at, 1.6, 0.5, taiko(34, 3.0, 3.8))
    for i, f in enumerate((73.4, 146.8, 293.7, 440.0, 587.3)):
        add(at, 0.3, 0.2 + 0.15 * i, steel(f, 6.0, 0.7))
    add(at, 0.22, 0.4, choir((73.4, 110.0, 146.8, 220.0), 7) * hump(7, 0.12))
    add(at, 0.18, 0.6, choir((147.5, 221.0, 294.0, 440.0), 7) * hump(7, 0.12))
    for i, k in enumerate((10, 8, 7, 5, 3, 5)):
        add(at + 2 + i * (0.75 if i < 5 else 0.9), 0.42, 0.4 + 0.04 * i, pluck(tone(k), 4.5, 0.5))
    y = hall(spread(beats * BEAT + 1.0, *parts), 2.4, 0.33)
    # tiche struny zesilit, buben a logo ztlumit, jinak by na mobilu byl slyset jen boj
    level = np.sqrt(np.maximum(0, smooth((y ** 2).mean(0), 0.5)))
    y = y / (level + 0.12 * level.max()) ** 0.62
    return np.tanh(y / np.abs(y).max() * 2.2)


def subtitle(text, k):
    img = Image.new("RGBA", (round(1920 * k), round(BAR_H * k)))
    font = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", round(40 * k))
    d = ImageDraw.Draw(img)
    assert d.textlength(text, font=font) < 1800 * k, text
    d.text((960 * k, (BAR_H / 2 - 4) * k), text, font=font, fill=(240, 230, 208, 255), anchor="mm")
    return img


def main(log, targets):
    found = [m.groups() for m in re.finditer(r"ZABER (\w+) ([\d.]+)", log)]
    begin = {name: float(at) for name, at in found}
    names = [name for name, _ in found]
    count = {n: len([f for f in os.listdir(os.path.join(FILM, n)) if f.endswith(".png")]) for n in names}
    assert all(c % 25 == 0 for c in count.values()), count
    start, end, b = {}, {}, 0
    for n in names:
        start[n] = b
        b += count[n] // 25
        end[n] = b
    total = b * BEAT
    print("zaberu", len(names), "delka %.1f s" % total)
    with Image.open(os.path.join(FILM, names[0], "0000.png")) as first:
        width, height = first.size
    scale = height / 1080
    bar = round(BAR_H * scale)

    voices, effects = np.zeros((2, int(total * SR))), np.zeros((2, int(total * SR)))
    overlays = []
    for name, line, a, z, early, texts in LINES:
        x = load(os.path.join(READY, "Hlasy", line + ".wav"))[:, int(a * SR):int(z * SR)]
        edge = int(0.03 * SR)
        x[:, :edge] *= np.linspace(0, 1, edge)
        x[:, -edge:] *= np.linspace(1, 0, edge)
        at = start[name] * BEAT - early
        put(voices, at, x / np.abs(x).max() * 0.85)
        overlays += [(at + s, at + e, [subtitle(text, scale) for text in both]) for s, e, *both in texts]
    cache = {}
    for sound, when, volume, pitch, far in re.findall(r"ZVUK (\w+) ([\d.]+) ([\d.]+) ([\d.]+) (\d+)", log):
        for name in names:
            offset = float(when) - begin[name]
            if -0.05 <= offset < count[name] / 30 and int(far) < 4200:
                if sound not in cache:
                    cache[sound] = load(os.path.join(READY, "Zvuky", sound + ".wav"))
                put(effects, start[name] * BEAT + offset, cache[sound], float(volume) * min(1, 1 - (int(far) - 700) / 3500) * 0.7)
    ambient = load(os.path.join(READY, "Zvuky", "Okoli.wav"))
    ambient = np.tile(ambient, int(total * SR / ambient.shape[1]) + 1)[:, : int(total * SR)]
    if "vodopad" in start:
        # hukot je slyset uz kousek pred strihem
        roar = load(os.path.join(READY, "Zvuky", "Vodopad.wav"))[:, : int((count["vodopad"] / 30 + 1.2) * SR)]
        put(effects, start["vodopad"] * BEAT - 0.6, roar * np.minimum(1, np.minimum(np.linspace(0, 6, roar.shape[1]), np.linspace(6, 0, roar.shape[1]))), 0.8)
    music = score(start, end, b)[:, : int(total * SR)]
    music /= np.abs(music).max()
    # pod hlasem hudba ustoupi
    loud = smooth((np.abs(voices[0]) > 0.02).astype(float), 0.35)
    duck = 1 - 0.55 * np.clip(loud * 2, 0, 1)
    y = music * 0.8 * duck + voices + effects * 0.55 * duck + ambient * 0.10
    y = np.tanh(y * 1.15)
    y /= np.abs(y).max() / 0.92
    fade = int(2.2 * SR)
    y[:, -fade:] *= np.linspace(1, 0, fade)
    sound = os.path.join(FILM, "zvuk.wav")
    with wave.open(sound, "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((y.T * 32767).astype("<i2").tobytes())

    logo = Image.open(os.path.join(READY, "Uvod", "Logo.png")).convert("RGBA").resize((round(1100 * scale), round(506 * scale)), Image.LANCZOS)
    shade = Image.new("RGBA", (width, height))
    glow = Image.new("L", (width, height))
    ImageDraw.Draw(glow).ellipse([v * scale for v in (300, 260, 1620, 820)], fill=150)
    shade.putalpha(glow.filter(ImageFilter.GaussianBlur(140 * scale)))
    shade.alpha_composite(logo, (round(410 * scale), round(287 * scale)))

    args = ["ffmpeg", "-y", "-loglevel", "error"]
    for n in names:
        args += ["-framerate", "30", "-i", os.path.join(FILM, n, "%04d.png")]
    k = len(names)

    def still(name, img):
        """Prida obrazek jako vstup a vrati jeho poradi"""
        path = os.path.join(FILM, name + ".png")
        img.save(path)
        args.extend(["-loop", "1", "-framerate", "30", "-t", f"{total:.3f}", "-i", path])
        return args.count("-i") - 1

    at = start[TITLE[0]] * BEAT + TITLE[1]
    graph = "".join(f"[{i}:v]{GRADE.get(n, 'null')}[c{i}];" for i, n in enumerate(names)) + "".join(f"[c{i}]" for i in range(k))
    graph += f"concat=n={k}:v=1,format=yuv420p,drawbox=0:0:{width}:{bar}:black:fill,drawbox=0:{height - bar}:{width}:{bar}:black:fill,fade=in:st=0:d=1.6[film]"
    graph += f";[{still('logo', shade)}:v]format=rgba,fade=in:st={at:.3f}:d=0.7:alpha=1[logo];[film][logo]overlay=0:0:enable='gte(t,{at:.3f})',fade=out:st={total - 1.8:.3f}:d=1.8,split={len(targets)}"
    graph += "".join(f"[v{t}_0]" for t in range(len(targets)))
    for t in range(len(targets)):
        for i, (a, z, both) in enumerate(overlays):
            graph += f";[{still(f'titulek{t}_{i}', both[t])}:v]format=rgba,fade=in:st={a:.3f}:d=0.25:alpha=1,fade=out:st={z - 0.25:.3f}:d=0.25:alpha=1[s{t}_{i}]"
            graph += f";[v{t}_{i}][s{t}_{i}]overlay=0:{height - bar}:enable='between(t,{a:.3f},{z:.3f})'[v{t}_{i + 1}]"
    args += ["-i", sound]
    voice = args.count("-i") - 1
    args += ["-filter_complex", graph]
    for t, target in enumerate(targets):
        args += ["-map", f"[v{t}_{len(overlays)}]", "-map", f"{voice}:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total:.3f}", target]
    subprocess.run(args, check=True)
    for target in targets:
        print("HOTOVO", target, "%.1f MB" % (os.path.getsize(target) / 1e6))

if __name__ == "__main__":
    main(open(sys.argv[1], encoding="utf-8", errors="ignore").read(), sys.argv[2:])
