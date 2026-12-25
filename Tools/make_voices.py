"""Nahraje namluvene dialogy ze Zdroje/Prevedeno/Hlasy a naplni jimi tabulku DT_Voices. Nahravky dela namluv.py a strihej_hlasy.py."""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lowpoly import *  # noqa: E402,F403

DST = "/Game/Metin/Voices"
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Hlasy")
fade = unreal.load_asset("/Game/Metin/Sounds/SA_Metin")
rows = []
for name, mouth in json.load(open(os.path.join(SRC, "usta.json"))).items():
    run_import(os.path.join(SRC, name + ".wav"), DST, f"V_{name}")
    wave = unreal.load_asset(f"{DST}/V_{name}")
    wave.set_editor_property("attenuation_settings", fade)
    EAL.save_loaded_asset(wave, False)
    rows.append({"Name": name, "Sound": f"{DST}/V_{name}.V_{name}", "Mouth": mouth})
f = unreal.DataTableFactory()
f.set_editor_property("struct", unreal.VoiceRow.static_struct())
table, _ = fresh("DT_Voices", DST, unreal.DataTable, f)
out("hlasy", len(rows), "chyby", unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(table, json.dumps(rows)))
EAL.save_loaded_asset(table, False)
bp("/Game/Variant_Combat/Blueprints/BP_CombatGameMode", voice_table=table)
out("HOTOVO hlasy")
