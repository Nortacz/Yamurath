"""Preklady z preklady.py do tabulky DT_Texts. Zaroven ohlasi kazdy text hry, ktery preklad nema, a preklad, ktery uz nikdo nepouziva."""
import glob
import json
import os
import re
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lowpoly import *  # noqa: E402,F403
from preklady import EN  # noqa: E402

TEXTS = "/Game/Metin/Texts"


def plain(text):
    """Text z vypisu tabulky, nekdy je zabaleny do INVTEXT nebo NSLOCTEXT"""
    m = re.fullmatch(r'(?:INVTEXT|NSLOCTEXT)\((?:.*, )?"((?:[^"\\]|\\.)*)"\)', text, re.S)
    return m[1].replace("\\n", "\n").replace('\\"', '"') if m else text

f = unreal.DataTableFactory()
f.set_editor_property("struct", unreal.LanguageRow.static_struct())
table, _ = fresh("DT_Texts", TEXTS, unreal.DataTable, f)
rows = [dict(Name=f"T{i:03}", Czech=k, English=v) for i, (k, v) in enumerate(EN.items())]
out("texty", len(rows), "chyby", unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(table, json.dumps(rows)))
EAL.save_loaded_asset(table, False)

# --- co hra opravdu rika: kod, tabulky a lide s kameny ve svete
SKIP = {"Čeština"}
used = set()
for path in glob.glob(os.path.join(HERE, "..", "Source", "Yamurath", "**", "*.cpp"), recursive=True):
    if "Test" in path or "Vyfotit" in path:
        continue
    code = re.sub(r'(UE_LOG|AddInfo)\(.*', "", open(path, encoding="utf-8-sig").read())
    for text in re.findall(r'TEXT\("((?:[^"\\]|\\.)*)"\)', code):
        text = text.replace("\\n", "\n").replace('\\"', '"')
        if text in EN or re.search("[áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]", text):
            used.add(text)
for path, fields in (("/Game/Metin/Quests/DT_Quests", ("Title", "Task", "Offer", "Waiting", "Thanks")), ("/Game/Metin/Armor/DT_Armor", ("DisplayName",)),
                     ("/Game/Metin/Weapons/DT_Weapons", ("DisplayName",)), ("/Game/Metin/Monsters/DT_Monsters", ("DisplayName",))):
    data = json.loads(unreal.DataTableFunctionLibrary.export_data_table_to_json_string(unreal.load_asset(path)))
    used |= {plain(r[k]) for r in data for k in fields}
world = open(os.path.join(HERE, "make_world.py"), encoding="utf-8").read()
used |= set(re.findall(r'"([^"]* Yamur)"', world)) | {t for m in re.findall(r'^person\("\w+", "([^"]+)".*?"([^"]*[.?!])"', world, re.M) for t in m}
used |= set(re.findall(r'title="([^"]+)", greeting="([^"]+)"', world)[0])
places = set(re.findall(r'\("([^"]+)", (?:\(0, -200\)|w\[)', open(os.path.join(HERE, "make_map.py"), encoding="utf-8").read()))
out("NEPRELOZENO", sorted(used - set(EN) - SKIP))
out("NEPOUZITO", sorted(set(EN) - used - places))
holes = lambda t: sorted(re.findall(r"\{\d\}|%\.0f|%%|\n", t))
out("JINE HODNOTY", [k for k, v in EN.items() if holes(k) != holes(v)])
out("HOTOVO texty")
