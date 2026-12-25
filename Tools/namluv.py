"""Namluvi dialogy modelem Qwen3-TTS (Apache 2.0) primo v PC, na procesoru. Spousti se Pythonem ze Zdroje/Hlasy/venv.
namluv.py vzor [postava ...]  = ukazka hlasu podle popisu VOICES
namluv.py vety [postava ...]  = vsechny vety postavy stejnym hlasem, jaky ma jeji vzor
Hotove soubory preskoci, pro novy pokus je staci smazat. Vystup Zdroje/Hlasy/syrove."""
import os
import sys
import time

import soundfile
import torch
from qwen_tts import Qwen3TTSModel

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hlasy import SAMPLES, VOICES, speakers  # noqa: E402

HOME = os.path.join(os.path.dirname(HERE), "Zdroje", "Hlasy")
OUT = os.path.join(HOME, "syrove")
torch.set_num_threads(int(os.environ.get("VLAKEN", 6)))


def model(name):
    return Qwen3TTSModel.from_pretrained(os.path.join(HOME, "qwen", name), device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")


def record(names, make):
    """Vety naraz: procesor ceka hlavne na pamet, takze davka trva skoro stejne jako jedna veta"""
    start = time.time()
    torch.manual_seed(int(os.environ.get("SEED", 7)))
    waves, rate = make()
    for name, wave in zip(names, waves):
        soundfile.write(os.path.join(OUT, name + ".wav"), wave, rate)
        print(f"OK {name} {len(wave) / rate:.1f} s", flush=True)
    print(f"davka {len(names)}: {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    kind, who = sys.argv[1], sys.argv[2:] or list(VOICES)
    missing = lambda name: not os.path.exists(os.path.join(OUT, name + ".wav"))  # noqa: E731
    if kind == "vzor":
        todo = [w for w in who if missing(f"vzor_{w}")]
        if todo:
            tts = model("VoiceDesign")
            record([f"vzor_{w}" for w in todo], lambda: tts.generate_voice_design(text=[SAMPLES[w] for w in todo], language=["Japanese"] * len(todo), instruct=[VOICES[w] for w in todo], max_new_tokens=220))
    else:
        tts = model("Base")
        voice = {w: tts.create_voice_clone_prompt(ref_audio=os.path.join(OUT, f"vzor_{w}.wav"), ref_text=SAMPLES[w], x_vector_only_mode=False)[0] for w in who}
        # podobne dlouhe vety k sobe, davka trva tak dlouho jako jeji nejdelsi veta
        todo = sorted(((len(text), name, text, w) for w in who for name, text in speakers()[w] if missing(name)), reverse=True)
        for i in range(0, len(todo), 10):
            part = todo[i:i + 10]
            record([p[1] for p in part], lambda: tts.generate_voice_clone(text=[p[2] for p in part], language=["Japanese"] * len(part), voice_clone_prompt=[voice[p[3]] for p in part], max_new_tokens=60 + part[0][0] * 5))
    print("HOTOVO", kind, *who)
