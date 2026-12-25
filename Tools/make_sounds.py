"""Vyrobi vsechny zvuky hry vypoctem (zadne stazene nahravky) do Zdroje/Prevedeno/Zvuky. Spousti se obycejnym Pythonem s numpy."""
import math
import os
import sys
import wave

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Zvuky")
rnd = np.random.default_rng(7)


def t(sec):
    return np.arange(int(sec * SR)) / SR


def noise(sec):
    return rnd.uniform(-1, 1, int(sec * SR))


def band(x, freq, q=1.0, kind="band"):
    """Filtr, jehoz kmitocet se muze v case menit"""
    f = 2 * np.sin(np.pi * np.minimum(np.broadcast_to(freq, x.shape), 9000) / SR)
    low = mid = 0.0
    y = np.empty_like(x)
    damp = 1.0 / q
    for i, (s, k) in enumerate(zip(x.tolist(), f.tolist())):
        low += k * mid
        high = s - low - damp * mid
        mid += k * high
        y[i] = mid if kind == "band" else low
    return y


def sweep(a, b, sec):
    """Ton klouzajici z a do b"""
    x = t(sec)
    return np.sin(2 * np.pi * np.cumsum(a * (b / a) ** (x / sec)) / SR)


def fall(sec, speed):
    x = t(sec)
    return np.minimum(1, x * 400) * np.exp(-x * speed)


def hump(sec, peak=0.4):
    x = t(sec) / sec
    return np.where(x < peak, np.sin(x / peak * np.pi / 2), np.cos((x - peak) / (1 - peak) * np.pi / 2)) ** 2


def partials(freqs, sec, speed):
    x = t(sec)
    return sum(np.sin(2 * np.pi * f * x + i) * np.exp(-x * speed * (1 + 0.45 * i)) / (1 + 0.5 * i) for i, f in enumerate(freqs)) * np.minimum(1, x * 900)


def mix(sec, *parts):
    """parts = (zacatek, hlasitost, zvuk); co presahne konec, se ztrati"""
    y = np.zeros(int(sec * SR))
    for at, gain, s in parts:
        i = int(at * SR)
        s = s[: max(0, len(y) - i)]
        y[i:i + len(s)] += gain * s
    return y


def crackle(sec, count, low=300, high=2500):
    """Odletujici kaminky"""
    return mix(sec, *((rnd.uniform(0, 1) ** 2 * sec * 0.8, rnd.uniform(0.2, 1), band(noise(0.05), rnd.uniform(low, high), 3) * fall(0.05, 90)) for _ in range(count)))


def save(name, y, peak=0.8):
    y = np.atleast_2d(y)
    y = y / max(1e-9, np.abs(y).max()) * peak
    assert np.isfinite(y).all(), name
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as f:
        f.setnchannels(len(y))
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((y.T * 32767).astype("<i2").tobytes())
    print(f"{name:10} {y.shape[1] / SR:6.2f} s  prumer {np.sqrt((y ** 2).mean()):.3f}")


def whoosh(sec, low, high):
    return band(noise(sec), low + (high - low) * hump(sec, 0.45), 1.6) * hump(sec, 0.45)


def bell(freq, sec=1.4, speed=3.0):
    return partials([freq, freq * 2.0, freq * 3.01, freq * 4.2], sec, speed)


def anvil(k=1.0):
    return partials([1180 * k, 2740 * k, 3910 * k, 5480 * k, 7020 * k], 1.0, 5.0) + 0.5 * band(noise(1.0), 3000, 1) * fall(1.0, 120)


def growl(sec, a, b):
    x = t(sec)
    pitch = np.interp(x, [0, sec * 0.25, sec], [a, a * 1.15, b]) * (1 + 0.12 * band(noise(sec), 30, 1, "low"))
    saw = 2 * (np.cumsum(pitch) / SR % 1) - 1 + 0.35 * noise(sec)
    return (band(saw, 480, 3) + 0.6 * band(saw, 1050, 4) + 0.3 * band(saw, 2300, 4)) * hump(sec, 0.2)


def pluck(freq, sec=3.0, bright=0.6):
    """Struna kota (Karplus-Strong)"""
    n, p = int(sec * SR), int(SR / freq)
    first = rnd.uniform(-1, 1, p)
    first = bright * first + (1 - bright) * (first + np.roll(first, 1) + np.roll(first, 2)) / 3
    y = np.zeros(n + p)
    y[:p] = first
    for i in range(p, n, p):
        block = y[i - p:i]
        y[i:i + p] = (0.5 * (block + np.roll(block, 1)) * 0.996)[: len(y[i:i + p])]
    y = y[:n] * np.minimum(1, (n - np.arange(n)) / (0.2 * SR))
    return y


def flute(freq, sec):
    """Sakuhaci: ton s dechem a vibratem, ktere prijde az na konci"""
    x = t(sec)
    vib = 1 + 0.012 * np.clip(x / sec * 2 - 0.6, 0, 1) * np.sin(2 * np.pi * 5.1 * x)
    bend = 1 - 0.05 * np.exp(-x * 9)
    ph = 2 * np.pi * np.cumsum(freq * vib * bend) / SR
    env = np.minimum(1, x / 0.18) * np.minimum(1, (sec - x) / 0.35)
    return (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph) + 0.22 * band(noise(sec), freq * 1.5, 4)) * env


# --- kouzla: vrstvy ve stereu a dozvuk velkeho prostoru
def cut(x, low, high):
    """Mekky vyrez kmitoctu, staly po celou dobu"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) * (1 / (1 + (low / np.maximum(f, 1)) ** 4)) * (1 / (1 + (f / high) ** 4)), len(x))


def drive(x, k):
    """Prebuzeni prida vyssi tony, takze hluboka rana je slyset i na malych reproduktorech"""
    return np.tanh(x / max(1e-9, np.abs(x).max()) * k) / np.tanh(k)


def spread(sec, *parts):
    """parts = (zacatek, hlasitost, strana 0 az 1 nebo dvojice odkud kam, zvuk)"""
    y = np.zeros((2, int(sec * SR)))
    for at, gain, pan, s in parts:
        i = int(at * SR)
        s = s[: max(0, y.shape[1] - i)]
        s = s * np.minimum(1, (len(s) - np.arange(len(s))) / (0.06 * SR))   # bez dotazeni do ticha konec vrstvy lupne
        side = np.linspace(*pan, len(s)) if isinstance(pan, tuple) else np.full(len(s), pan)
        y[0, i:i + len(s)] += gain * np.cos(side * np.pi / 2) * s
        y[1, i:i + len(s)] += gain * np.sin(side * np.pi / 2) * s
    return y


def hall(y, sec=1.8, amount=0.35, dark=4500):
    """Dozvuk: kazde ucho slysi jiny doznivajici sum"""
    n = y.shape[1]
    size = 2 ** int(np.ceil(np.log2(n + sec * SR)))
    wet = []
    for ch in y:
        x = t(sec)
        ir = cut(rnd.normal(size=len(x)) * np.exp(-x * 5.5 / sec) * np.minimum(1, x * 60), 180, dark)
        w = np.fft.irfft(np.fft.rfft(ch, size) * np.fft.rfft(ir, size), size)[:n]
        wet.append(w / max(1e-9, np.sqrt((w ** 2).mean())) * np.sqrt((ch ** 2).mean()))
    end = np.minimum(1, (n - np.arange(n)) / (0.25 * SR))
    return (y + amount * np.array(wet)) * end


def taiko(low=52, sec=1.1, hard=2.6):
    """Velky buben: rychle klesajici ton, uder kuze a prebuzeni"""
    x = t(sec)
    skin = np.sin(2 * np.pi * np.cumsum(low * (1 + 1.9 * np.exp(-x * 34))) / SR) * np.exp(-x * 5.2)
    return drive(skin + 0.45 * cut(noise(sec), 180, 1500) * np.exp(-x * 60) + 0.25 * np.sin(2 * np.pi * low * 2.4 * x) * np.exp(-x * 13), hard)


def steel(freq, sec=1.8, speed=2.6):
    """Zvoneni cepele: dvojice blizkych tonu, ktere se o sebe chveji"""
    x = t(sec)
    return sum(np.sin(2 * np.pi * freq * k * d * x + k) * np.exp(-x * speed * (0.6 + 0.35 * i)) / (1 + 0.6 * i)
               for i, k in enumerate((1, 1.483, 2.214, 2.93, 3.87)) for d in (0.9985, 1.0015)) * np.minimum(1, x * 500)


def slash(sec, low, high, peak=0.42):
    """Rez vzduchem: siroky sum, uzky svist a nahly konec"""
    env = hump(sec, peak) ** 1.5
    path = low + (high - low) * hump(sec, peak)
    return (band(noise(sec), path, 1.1) + 0.55 * band(noise(sec), path * 1.9, 6) + 0.5 * band(noise(sec), path * 0.35, 1.4)) * env


def choir(chord, sec):
    """Sbor: rozladene pily pres dve samohlaskove resonance"""
    x = t(sec)
    out = np.zeros(len(x))
    for f in chord:
        for d in (0.994, 1.0, 1.007):
            phase = np.cumsum(f * d * (1 + 0.004 * np.sin(2 * np.pi * (4.6 + d) * x + f))) / SR
            out += 2 * (phase % 1) - 1
    return cut(out, 380, 720) + 0.45 * cut(out, 950, 1350) + 0.16 * cut(out, 2500, 3300)


def sparks(sec, count, scale, low=2, high=5):
    """Jiskreni: kratke zvonky z japonske stupnice, ke konci ridnou"""
    return [(sec * rnd.uniform(0, 1) ** 1.6, rnd.uniform(0.15, 0.6), rnd.uniform(0.05, 0.95), steel(rnd.choice(scale) * 2.0 ** int(rnd.integers(low, high)), 0.5, 9)) for _ in range(count)]


def debris(sec, count):
    return [(0.05 + sec * 0.75 * rnd.uniform(0, 1) ** 1.8, rnd.uniform(0.15, 0.9), rnd.uniform(0, 1), cut(noise(0.12), rnd.uniform(200, 900), rnd.uniform(1200, 5200)) * fall(0.12, rnd.uniform(40, 110))) for _ in range(count)]


INSEN = (146.83, 155.56, 196.0, 220.0, 261.63)


def aura():
    """Zavolani sily mece: buben, stoupajici vir, sbor a jiskry"""
    sec = 2.9
    x = t(2.4)
    swell = np.minimum(1, x / 0.35) * np.exp(-np.maximum(0, x - 0.7) * 1.7)
    return hall(spread(sec, (0, 1.0, 0.5, taiko(55)), (0, 0.55, (0.1, 0.9), slash(0.9, 250, 4200, 0.7)), (0.04, 0.10, 0.35, choir((146.83, 220.0, 293.66), 2.4) * swell), (0.06, 0.10, 0.65, choir((147.5, 293.0, 440.0), 2.4) * swell),
                       (0.1, 0.16, 0.5, steel(587.3, 2.4, 1.6)), *((0.16 + 0.085 * i, 0.16, 0.25 + 0.1 * i, steel(f, 1.4, 3.2)) for i, f in enumerate((587.3, 784, 880, 1174.7, 1568))), *((0.3 + a, 0.16 * g, p, z) for a, g, p, z in sparks(1.8, 26, INSEN))), 2.2, 0.5)


def spin():
    """Tri otocky kolem hlavy, zvuk obiha z ucha do ucha"""
    turns = [(0.02 + 0.2 * i, 0.9 + 0.12 * i, (0.05, 0.95) if i % 2 else (0.95, 0.05), slash(0.32, 260 + 60 * i, 2700 + 500 * i)) for i in range(3)]
    return hall(spread(1.6, *turns, *((0.12 + 0.2 * i, 0.10, 0.2 + 0.3 * i, steel(1050 + 210 * i, 0.9, 5)) for i in range(3)), (0, 0.55, 0.5, drive(cut(noise(0.95), 40, 170), 2) * hump(0.95, 0.5)), (0.52, 0.6, 0.5, taiko(70, 0.6)),
                       *((0.25 + a, 0.12 * g, p, z) for a, g, p, z in sparks(0.7, 10, INSEN, 3, 5))), 1.2, 0.35)


def dash():
    """Vystreleni dopredu: prasknuti, stlaceny vzduch a cepel na konci"""
    x = t(0.7)
    return hall(spread(1.5, (0, 0.8, 0.5, taiko(74, 0.5, 3.2)), (0, 0.5, 0.5, cut(noise(0.08), 900, 7000) * fall(0.08, 60)), (0, 1.0, (0.2, 0.85), slash(0.55, 300, 4600, 0.28)), (0, 0.5, 0.5, drive(sweep(330, 62, 0.7), 1.6) * np.exp(-x * 5)),
                       (0.24, 0.9, (0.8, 0.3), slash(0.26, 700, 5200)), (0.3, 0.2, 0.55, steel(1318, 1.1, 4))), 1.1, 0.35)


def slam():
    """Uder do zeme: prasknuti skaly, hluboka vlna, dunici dozvuk a padajici kameni"""
    x = t(2.4)
    rumble = drive(cut(noise(2.4), 25, 130), 2.4) * np.exp(-x * 2.1) * (0.75 + 0.25 * np.sin(2 * np.pi * 7 * x))
    return hall(spread(3.0, (0, 1.2, 0.5, taiko(38, 1.8, 3.6)), (0, 0.8, 0.42, drive(cut(noise(0.35), 300, 3800), 3) * fall(0.35, 19)), (0.018, 0.6, 0.6, drive(cut(noise(0.4), 120, 900), 3) * fall(0.4, 13)), (0, 0.75, 0.5, rumble),
                       (0.02, 0.09, 0.5, steel(392, 1.8, 2.8)), *((a, 0.5 * g, p, z) for a, g, p, z in debris(2.3, 90))), 2.4, 0.42, 2600)


def loop(sec, parts):
    """Smycka: doznivani za koncem se vrati na zacatek, takze spoj neni slyset"""
    n = int(sec * SR)
    y = np.zeros((2, n))
    for at, gain, pan, s in parts:
        idx = (int(at * SR) + np.arange(len(s))) % n
        y[0, idx] += gain * math.cos(pan * math.pi / 2) * s
        y[1, idx] += gain * math.sin(pan * math.pi / 2) * s
    return y


def music():
    beat, bars = 60 / 66, 18
    # in-sen: D Es G A C
    scale = [146.83, 155.56, 196.0, 220.0, 261.63]
    tone = lambda k: scale[k % 5] * 2 ** (k // 5)
    parts, k = [], 7
    for bar in range(bars):
        at = bar * 4 * beat
        parts.append((at, 0.8, 0.45, pluck(tone([0, 2, 3, 0, 4, 2][bar % 6]) / 2, 5, 0.4)))
        for step in (0, 1, 1.5, 2, 3, 3.5):
            if rnd.random() < (0.9 if step in (0, 2) else 0.5):
                k = int(np.clip(k + rnd.choice([-2, -1, -1, 1, 1, 2]), 3, 13))
                parts.append((at + step * beat + rnd.uniform(0, 0.02), rnd.uniform(0.35, 0.6), rnd.uniform(0.3, 0.7), pluck(tone(k), 3.2)))
        if bar % 6 == 5:
            for j in range(6):
                parts.append((at + 2 * beat + j * 0.07, 0.3, 0.6, pluck(tone(6 + j), 3)))
        if bar % 3 == 1:
            parts.append((at + beat, 0.2, 0.55, flute(tone(int(rnd.choice([7, 8, 10]))), 4.2 * beat)))
            parts.append((at + 5.3 * beat, 0.17, 0.55, flute(tone(int(rnd.choice([5, 7]))), 2.4 * beat)))
    return loop(bars * 4 * beat, parts)


def nature():
    sec = 32
    parts = []
    for pan in (0.15, 0.85):
        spectrum = np.fft.rfft(rnd.normal(size=sec * SR))
        f = np.fft.rfftfreq(sec * SR, 1 / SR)
        wind = np.fft.irfft(spectrum / (1 + (f / 260) ** 1.4) * (f > 40))
        x = t(sec)
        gust = 0.6 + 0.25 * np.sin(2 * np.pi * x * 2 / sec + pan * 5) + 0.15 * np.sin(2 * np.pi * x * 5 / sec + pan)
        parts.append((0, 0.5, pan, wind / np.abs(wind).max() * gust))
    for _ in range(13):
        at, pan, base, gain = rnd.uniform(0, sec), rnd.uniform(0, 1), rnd.uniform(2600, 4600), rnd.uniform(0.03, 0.09)
        for j in range(int(rnd.integers(2, 6))):
            d = rnd.uniform(0.06, 0.14)
            parts.append((at + j * 0.17, gain, pan, sweep(base * rnd.uniform(0.9, 1.1), base * rnd.uniform(0.8, 1.35), d) * hump(d)))
    return loop(sec, parts)


def waterfall():
    """Hukot padajici vody: siroky sum, hluboke duneni a cakance; hraje z jednoho mista, proto mono"""
    sec = 9
    f = np.fft.rfftfreq(sec * SR, 1 / SR)
    x = t(sec)
    y = np.zeros(sec * SR)
    for low, high, gain, wobble in ((35, 140, 0.8, 3), (180, 900, 1.0, 5), (900, 5200, 0.5, 11)):
        s = np.fft.irfft(np.fft.rfft(rnd.normal(size=sec * SR)) / np.sqrt(1 + (f / high) ** 4) * (f > low))
        y += gain * s / s.std() * (1 + 0.18 * np.sin(2 * np.pi * x * wobble / sec + wobble))
    drops = [(rnd.uniform(0, sec), rnd.uniform(0.4, 1.3), 0.5, sweep(a, a * 1.7, 0.05) * hump(0.05)) for a in rnd.uniform(420, 1300, 90)]
    return (y + loop(sec, drops).sum(0))[None]


SOUNDS = {
    "Svih": lambda: spread(0.42, (0, 1, (0.3, 0.7), slash(0.3, 380, 3100)), (0.1, 0.05, 0.6, steel(1720, 0.3, 12))),
    "Zasah": lambda: spread(0.5, (0, 1, 0.5, taiko(92, 0.32, 3)), (0, 0.8, 0.45, drive(cut(noise(0.14), 700, 5200), 2.5) * fall(0.14, 38)), (0.012, 0.45, 0.6, drive(cut(noise(0.2), 250, 1300), 2) * fall(0.2, 26)), (0, 0.12, 0.55, steel(1430, 0.45, 9))),
    "Rana": lambda: mix(0.35, (0, 1, sweep(120, 55, 0.25) * fall(0.25, 15)), (0, 0.7, band(noise(0.15), 600, 1) * fall(0.15, 35)), (0.01, 0.1, partials([900, 1730, 2600], 0.3, 18))),
    "Smrt": lambda: growl(0.75, 105, 48),
    "Aura": aura,
    "Toceni": spin,
    "Vypad": dash,
    "Dopad": slam,
    "Mince": lambda: mix(0.5, *((0.055 * i, 0.7, partials([f, f * 1.51, f * 2.4], 0.3, 14)) for i, f in enumerate((3150, 3720, 3400)))),
    "Vec": lambda: mix(0.6, (0, 0.5, band(noise(0.18), 900, 1) * hump(0.18)), (0.08, 0.7, bell(784, 0.5, 8)), (0.17, 0.6, bell(1175, 0.4, 8))),
    "Lektvar": lambda: mix(0.8, *((0.1 * i + rnd.uniform(0, 0.03), 0.8, sweep(f, f * 1.9, 0.08) * hump(0.08)) for i, f in enumerate((320, 410, 350, 480, 430))), (0.55, 0.25, bell(1320, 0.25, 12))),
    "Level": lambda: mix(3.0, (0, 0.7, partials([98, 147, 233, 311, 466], 3.0, 1.2)), *((0.11 * i, 0.5, bell(f, 2.2, 2.0)) for i, f in enumerate((293.7, 392, 440, 587.3, 784, 880)))),
    "Kamen": lambda: mix(2.0, (0, 1, sweep(80, 28, 1.3) * fall(1.3, 3.5)), (0, 0.8, band(noise(1.2), 500, 0.8, "low") * fall(1.2, 4)), (0.05, 0.6, crackle(1.8, 70, 250, 3200))),
    "Vlna": lambda: mix(2.0, (0, 1, partials([62, 93, 131, 187, 262], 2.0, 1.6)), (0, 0.5, growl(1.2, 60, 40))),
    "Kovadlina": lambda: mix(1.5, (0, 0.8, anvil()), (0.32, 1, anvil(1.02))),
    "Nezdar": lambda: mix(0.9, (0, 0.8, partials([310, 497, 713, 1130], 0.4, 16)), (0.18, 0.8, sweep(260, 120, 0.5) * hump(0.5, 0.1))),
    "Hudba": music,
    "Okoli": nature,
    "Vodopad": waterfall,
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or SOUNDS:
        save(name, SOUNDS[name]())
