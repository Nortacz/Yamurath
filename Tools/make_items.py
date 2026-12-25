"""Vyrobi modely lootu, tabulku zbroje a naimportuje zvuky z make_sounds.py. Novy kus zbroje = novy radek v ROWS."""
import json
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lowpoly import *  # noqa: E402,F403

LOOT, SOUND, ARMOR = "/Game/Metin/Loot", "/Game/Metin/Sounds", "/Game/Metin/Armor"
GREY = "/Game/ParagonGreystone/Characters/Heroes/Greystone"
VC, PROP = unreal.MaterialExpressionVertexColor, unreal.MaterialProperty

# --- hladky material: barva z vrcholu, alfa 1 = kov
shiny, new = fresh("M_Item", LOOT, unreal.Material, unreal.MaterialFactoryNew())
if new:
    c = node(shiny, VC, -800, 0)
    MEL.connect_material_property(c, "", PROP.MP_BASE_COLOR)
    MEL.connect_material_property(c, "A", PROP.MP_METALLIC)
    MEL.connect_material_property(node(shiny, unreal.MaterialExpressionScalarParameter, -400, 200, parameter_name="Roughness", default_value=0.18), "", PROP.MP_ROUGHNESS)
    # vec na zemi musi byt videt i ve stinu
    k = node(shiny, unreal.MaterialExpressionMultiply, -400, 350, const_b=0.12)
    MEL.connect_material_expressions(c, "", k, "A")
    MEL.connect_material_property(k, "", PROP.MP_EMISSIVE_COLOR)
    MEL.recompile_material(shiny)
    EAL.save_loaded_asset(shiny, False)
matt, _ = fresh("MI_ItemMatt", LOOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
MEL.set_material_instance_parent(matt, shiny)
MEL.set_material_instance_scalar_parameter_value(matt, "Roughness", 0.55)
EAL.save_loaded_asset(matt, False)


def lathe(s, profile, color, at=(0, 0, 0), n=28):
    """Hladke teleso z obrysu [(polomer, vyska)] odspodu nahoru; dvakrat stejny bod po sobe = ostra hrana"""
    first = len(s.v)
    for i, (r, z) in enumerate(profile):
        (r0, z0), (r1, z1) = profile[max(i - 1, 0)], profile[min(i + 1, len(profile) - 1)]
        length = math.hypot(r1 - r0, z1 - z0) or 1.0
        nr, nz = (z1 - z0) / length, (r0 - r1) / length
        for k in range(n):
            u, v = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
            s.v.append((at[0] + r * u, at[1] + r * v, at[2] + z))
            s.n.append((nr * u, nr * v, nz))
            s.c.append(color)
    for i in range(len(profile) - 1):
        if profile[i] != profile[i + 1]:
            for k in range(n):
                a, b = first + i * n + k, first + i * n + (k + 1) % n
                s.t += [t for t in ((a, a + n, b), (b, a + n, b + n)) if len({s.v[j] for j in t}) == 3]
    return s


def loft(s, rings, color, n=48, square=5.0):
    """Hladke teleso z oblych obdelniku [(stred x, polovina x, polovina y, vyska)] odspodu nahoru; dvakrat stejny = ostra hrana"""
    first = len(s.v)
    grid = []
    for cx, rx, ry, z in rings:
        ring = []
        for k in range(n):
            u, v = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
            r = (abs(u) ** square + abs(v) ** square) ** (-1 / square)
            ring.append((cx + rx * u * r, ry * v * r, z))
        grid.append(ring)
    for i, ring in enumerate(grid):
        low, high = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
        for k in range(n):
            normal = cross(sub(ring[(k + 1) % n], ring[k - 1]), sub(high[k], low[k]))
            if dot(normal, normal) < 1e-9:
                normal = (0.0, 0.0, 1.0)
            s.v.append(ring[k])
            s.n.append(norm(normal))
            s.c.append(color)
    for i in range(len(rings) - 1):
        if rings[i] != rings[i + 1]:
            for k in range(n):
                a, b = first + i * n + k, first + i * n + (k + 1) % n
                s.t += [t for t in ((a, a + n, b), (b, a + n, b + n)) if len({s.v[j] for j in t}) == 3]
    return s


GOLD, CORK, IRON = (0.95, 0.62, 0.16, 1.0), (0.3, 0.17, 0.08, 0.0), (0.1, 0.1, 0.11, 1.0)


def potion(color):
    round_ = [(9 * math.cos(math.radians(a)), 8.2 + 9 * math.sin(math.radians(a))) for a in range(-60, 66, 7)]
    s = lathe(Shape(), [(0, 0.4), (4.5, 0.4), *round_, (3.1, 17.4), (2.9, 18.5), (2.9, 21.5), (2.9, 21.5), (4, 22), (4, 23.6), (2.9, 24)], color + (0.0,))
    lathe(s, [(3.3, 17.6), (4.1, 18.3), (3.3, 19)], GOLD)
    return lathe(s, [(2.5, 23.5), (2.7, 27), (2.7, 27), (0, 27.2)], CORK)


coins = Shape(11)
for x, y, z in ((0, 0, 0), (9, 4, 0), (-7, 7, 0), (-3, -9, 0), (2, 1, 1.9), (7, -4, 1.6), (1, 3, 3.6)):
    lathe(coins, [(0, 0), (5.6, 0), (6, 0.4), (6, 1.3), (5.6, 1.7), (5, 1.7), (5, 1.7), (4.7, 1.3), (4.7, 1.3), (0, 1.3)], GOLD, (x, y, z), 24)
sack = lathe(Shape(), [(0, 0), (11, 0), (15, 3.5), (16.5, 9), (14.5, 15), (8, 20.5), (4, 23), (4, 24.5), (7, 28.5), (6, 29.5), (0, 27)], (0.26, 0.13, 0.06, 0.0))
lathe(sack, [(4, 22.4), (5.4, 23.1), (5.4, 24.1), (4, 24.8)], GOLD)
sack.box((17, 0, 9.5), (1.0, 4.5, 4.5), GOLD)

# kovadlina na spalku, kladivo drzi kovar
anvil = lathe(Shape(), [(27, 0), (25, 6), (24.5, 42), (24.5, 42), (0, 42)], (0.16, 0.09, 0.05, 0.0))
lathe(anvil, [(25.2, 33), (26, 33.5), (26, 37), (25.2, 37.5)], IRON)
loft(anvil, [(0, 20, 12, 42), (0, 20, 12, 44.5), (0, 18.5, 10.5, 46), (0, 13, 8, 48.5), (0, 9.5, 6.3, 52), (0, 9, 6, 55), (0, 11.5, 6.6, 58.5), (-1, 17, 8, 61.5), (-2, 22, 9, 63.5), (-2, 24, 9.6, 65.5),
             (-2, 24, 9.6, 71.2), (-2, 23.4, 9.1, 72), (-2, 23.4, 9.1, 72), (-2, 0, 0, 72)], IRON)
# roh se plynule zuzuje a zveda do spicky
anvil.tube([(20 + 25 * k / 9, 0, 66.5 + 3.8 * (k / 9) ** 1.6, 8.2 * (1 - (k / 9) ** 1.7) + 0.6, 5.4 * (1 - (k / 9) ** 1.5) + 0.5) for k in range(10)], IRON, 28)

meshes = {}
for name, shape, mat in (("Yang", coins, shiny), ("HealthPotion", potion((0.55, 0.01, 0.01)), shiny), ("ManaPotion", potion((0.01, 0.05, 0.6)), shiny), ("Pytel", sack, matt), ("Kovadlina", anvil, matt)):
    collision = None
    if name == "Kovadlina":
        collision = Shape().box((0, 0, 36), (26, 25, 36), IRON)
    meshes[name] = mesh_asset(shape, f"{LOOT}/SM_{name}", mat, collision)
    out("model", name, len(shape.t), "trojuhelniku")

# --- zbroj: radek, jmeno, cast tela, level, obrana, zivot, vzhled postavy
skins = {p.split(".")[-1]: p.split(".")[0] for p in EAL.list_assets(f"{GREY}/Skins", True)}
bodies = dict(Knight=f"{ARMOR}/SK_Zbroj_Supiny", Radiant=f"{ARMOR}/SK_Zbroj_Obsidian", Tiger=f"{ARMOR}/SK_Zbroj_Stribro", Lion=f"{ARMOR}/SK_Zbroj_Lev", Dragon=f"{ARMOR}/SK_Zbroj_Drak")
ROWS = [
    ("Knight", "Šupinová zbroj", "Body", 1, 1, 0),
    ("Radiant", "Obsidiánová zbroj", "Body", 4, 3, 40),
    ("Tiger", "Zbroj bílého tygra", "Body", 8, 5, 80),
    ("Lion", "Lví zbroj", "Body", 10, 6, 110),
    ("Dragon", "Dračí zbroj", "Body", 12, 7, 140),
    ("LeatherHelmet", "Kožená helma", "Helmet", 2, 1, 10),
    ("IronHelmet", "Železná helma", "Helmet", 6, 2, 25),
    ("DragonHelmet", "Dračí helma", "Helmet", 10, 3, 50),
    ("WoodenShield", "Kruhový štít", "Shield", 3, 1, 0),
    ("IronShield", "Železný štít", "Shield", 7, 2, 0),
    ("DragonShield", "Dračí štít", "Shield", 11, 4, 0),
    ("LeatherBoots", "Kožené boty", "Boots", 2, 1, 0),
    ("IronBoots", "Železné boty", "Boots", 6, 1.5, 10),
    ("DragonBoots", "Dračí boty", "Boots", 10, 2, 20),
]

# helmy: jeden model ve trech kovech
def helmet(name, metal, trim):
    source = skins["SM_Greystone_TigerHelm"]
    path, look = f"{ARMOR}/SM_{name}", unreal.load_asset(f"{GREY}/Skins/WhiteTiger/Materials/M_Greystone_Helm")
    mesh = unreal.load_asset(path) if EAL.does_asset_exist(path) else EAL.duplicate_asset(source, path)
    inst, _ = fresh(f"MI_{name}", ARMOR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(inst, look)
    for k, v in (("MetalTint", metal), ("GoldTrimColor", trim)):
        MEL.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v, 1.0))
    EAL.save_loaded_asset(inst, False)
    for i in range(len(mesh.static_materials)):
        mesh.set_material(i, inst)
    EAL.save_loaded_asset(mesh, False)
    return mesh


helmets = dict(LeatherHelmet=helmet("LeatherHelmet", (0.09, 0.040, 0.016), (0.24, 0.14, 0.055)), IronHelmet=helmet("IronHelmet", (0.17, 0.18, 0.20), (0.42, 0.27, 0.09)), DragonHelmet=helmet("DragonHelmet", (0.012, 0.10, 0.055), (0.42, 0.27, 0.09)))


skeletons = set()
data = []
for row, name, slot, level, defense, hp in ROWS:
    mesh = unreal.load_asset(bodies[row]) if slot == "Body" else None
    if mesh:
        skeletons.add(mesh.get_editor_property("skeleton").get_path_name())
        out("vzhled", row, mesh.get_path_name())
    data.append(dict(Name=row, DisplayName=name, Slot=slot, Level=level, Defense=defense, HP=hp, Mesh=mesh.get_path_name() if mesh else "", HeadMesh=ref(helmets.get(row)), Icon=ref(icon(row))))
if len(skeletons) != 1:
    raise RuntimeError(f"vzhledy nemaji stejnou kostru: {skeletons}")
f = unreal.DataTableFactory()
f.set_editor_property("struct", unreal.ArmorRow.static_struct())
table, _ = fresh("DT_Armor", ARMOR, unreal.DataTable, f)
out("zbroj", unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(table, json.dumps(data)))
EAL.save_loaded_asset(table, False)

weapons = unreal.load_asset("/Game/Metin/Weapons/DT_Weapons")
rows = json.loads(unreal.DataTableFunctionLibrary.export_data_table_to_json_string(weapons))
for r in rows:
    r["DisplayName"], r["Level"] = dict(Novice=("Vlčí tesák", 1), Moon=("Meč úplňku", 5), Greatsword=("Drtič démonů", 10))[r["Name"]]
    r["Icon"] = ref(icon(r["Name"]))
out("mece", unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(weapons, json.dumps(rows)))
EAL.save_loaded_asset(weapons, False)

# --- zvuky: slabnou se vzdalenosti, hudba a okoli hraji porad dokola
fade, _ = fresh("SA_Metin", SOUND, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
s = fade.get_editor_property("attenuation")
s.set_editor_property("attenuation_shape_extents", unreal.Vector(700, 0, 0))
s.set_editor_property("falloff_distance", 3500.0)
fade.set_editor_property("attenuation", s)
EAL.save_loaded_asset(fade, False)
sounds = {}
folder = os.path.join(os.path.dirname(HERE), "Zdroje", "Prevedeno", "Zvuky")
for file in sorted(os.listdir(folder)):
    name = file[:-4]
    run_import(os.path.join(folder, file), SOUND, f"S_{name}")
    wave = unreal.load_asset(f"{SOUND}/S_{name}")
    loop = name in ("Hudba", "Okoli")
    wave.set_editor_property("looping", loop or name == "Vodopad")
    wave.set_editor_property("attenuation_settings", None if loop else fade)
    EAL.save_loaded_asset(wave, False)
    sounds[name] = wave
out("zvuky", len(sounds), *sounds)

B = "/Game/Variant_Combat/Blueprints"
bp(f"{B}/BP_CombatGameMode", yang_mesh=meshes["Yang"], health_potion_mesh=meshes["HealthPotion"], mana_potion_mesh=meshes["ManaPotion"], armor_mesh=meshes["Pytel"], logo=icon("Logo", "Uvod"), health_potion_icon=icon("HealthPotion"), mana_potion_icon=icon("ManaPotion"), sounds=sounds)
bp(f"{B}/BP_CombatPlayerController", armor_table=table, owned_armor=["Knight"], worn_armor=["Knight"])
out("HOTOVO")
