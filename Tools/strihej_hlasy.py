"""Ustrihne ticho, srovna hlasitost, prida ozveny a spocte otevreni ust. Ze Zdroje/Hlasy/syrove do Zdroje/Prevedeno/Hlasy + usta.json.
Vypise vety, ktere jsou podezrele dlouhe, kratke, tiche nebo s dirou uprostred. Spousti se Pythonem ze Zdroje/Hlasy/venv."""
import json
import os
import sys

import librosa
import numpy as np
import soundfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hlasy import speakers  # noqa: E402

READY = os.path.join(os.path.dirname(HERE), "Zdroje")
RAW, OUT = os.path.join(READY, "Hlasy", "syrove"), os.path.join(READY, "Prevedeno", "Hlasy")
DEEPER = {"Bubenik": 0.9, "Vyhnanec": 0.86}      # obr a ork: pomalejsi prehrani zni jako vetsi telo
RATE = 20  # hodnot ust za vterinu, stejne jako FVoiceRow::Rate


def loudness(x, sr, step):
    """Hlasitost po useccich v dB"""
    size = int(sr / step)
    x = np.pad(x, (0, -len(x) % size)).reshape(-1, size)
    return 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-7)


def echo(x, sr, taps):
    y = np.concatenate([x, np.zeros(int(sr * 0.9))])
    dry = y.copy()
    for delay, gain in taps:
        n = int(sr * delay)
        y[n:] += dry[:-n] * gain
    return y


def cut(x, sr):
    level = loudness(x, sr, 100)
    loud = np.flatnonzero(level > level.max() - 38)
    a, b = max(0, loud[0] / 100 - 0.06), loud[-1] / 100 + 0.22
    x = x[int(a * sr):int(b * sr)].copy()
    ramp = int(0.04 * sr)
    x[:ramp // 4] *= np.linspace(0, 1, ramp // 4)
    x[-ramp:] *= np.linspace(1, 0, ramp)
    # stejne nahlas u vsech: podle hlasitosti reci bez pomlk
    level = loudness(x, sr, 20)
    x *= 10 ** ((-19 - 10 * np.log10(np.mean(10 ** (level[level > level.max() - 25] / 10)))) / 20)
    return np.tanh(x * 1.05) / 1.05 if np.abs(x).max() > 0.9 else x


def mouth(x, sr):
    level = loudness(x, sr, RATE)
    top = np.percentile(level, 92)
    return [int(v) for v in np.clip((level - top + 24) / 24, 0, 1) ** 1.3 * 255]


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    table, odd, voices = {}, [], {}
    for who, lines in speakers().items():
        pitches, speeds, notes = [], [], []
        for name, text in lines:
            file = os.path.join(RAW, name + ".wav")
            if not os.path.exists(file):
                continue
            x, sr = soundfile.read(file)
            if who in DEEPER:
                x = librosa.resample(x, orig_sr=sr, target_sr=sr / DEEPER[who])
            x = cut(x, sr)
            table[name] = mouth(x, sr)
            seconds = len(x) / sr
            f0 = librosa.yin(x.astype(np.float32), fmin=55, fmax=420, sr=sr)
            level = librosa.feature.rms(y=x)[0][:len(f0)]
            pitches.append(pitch := np.median(f0[:len(level)][level > level.max() * 0.25]))
            letters = sum(c not in "、。！？　" for c in text)
            speeds.append(letters / seconds)
            notes.append((name, pitch, letters / seconds))
            quiet = loudness(x, sr, 20) < -45
            hole = max((len(run) for run in "".join("x" if q else " " for q in quiet).split()), default=0) / 20
            if not 2.6 < letters / seconds < 9.5 or hole > 1.6:
                odd.append(f"{name}: {seconds:.1f} s, {letters / seconds:.1f} znaku/s, ticho {hole:.1f} s")
            if who == "Duch":
                x = echo(x, sr, ((0.11, 0.28), (0.23, 0.2), (0.37, 0.13), (0.58, 0.07)))
            soundfile.write(os.path.join(OUT, name + ".wav"), np.clip(x, -1, 1), sr, subtype="PCM_16")
        if pitches:
            usual = np.median(pitches)
            odd += [f"{name}: hlas {p:.0f} Hz, jinak {usual:.0f} Hz" for name, p, _ in notes if not 0.66 < p / usual < 1.5]
            pace = np.median(speeds)        # preskocena slova vetu zrychli, zopakovana zpomali
            odd += [f"{name}: {s:.1f} znaku/s, jinak {pace:.1f}" for name, _, s in notes if not 0.62 < s / pace < 1.55]
            voices[who] = (round(float(np.median(pitches))), round(float(np.median(speeds)), 1), len(pitches))
    with open(os.path.join(OUT, "usta.json"), "w") as f:
        json.dump(table, f)
    print("vet", len(table), "celkem", round(sum(map(len, table.values())) / RATE / 60, 1), "min")
    print("vyska hlasu Hz, znaku/s, vet:", voices)
    print("PODEZRELE", len(odd), *odd, sep="\n  ")
