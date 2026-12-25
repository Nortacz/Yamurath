"""Vytvori modely, materialy a tabulku monster, loot, efekty a ovladani. Spousti se znovu po zmene cisel nize."""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lowpoly import *  # noqa: E402,F403

R = "/Game/Metin/Monsters"
FX = "/Game/Metin/Effects"
PROPS = "/Game/Metin/World"

low = lit_material("M_LowPoly", PROPS)

# --- svitici efekty: jas jde z barvy vrcholu, takze okraje mizi bez textury
glow, new = fresh("M_Glow", FX, unreal.Material, unreal.MaterialFactoryNew())
if new:
    glow.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    glow.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    glow.set_editor_property("two_sided", True)
    vc = node(glow, unreal.MaterialExpressionVertexColor, -800, 0)
    col = node(glow, unreal.MaterialExpressionVectorParameter, -800, 200, parameter_name="Color", default_value=unreal.LinearColor(1, 1, 1, 1))
    opa = node(glow, unreal.MaterialExpressionScalarParameter, -800, 400, parameter_name="Opacity", default_value=1.0)
    a = node(glow, unreal.MaterialExpressionMultiply, -600, 100)
    MEL.connect_material_expressions(vc, "R", a, "A")
    MEL.connect_material_expressions(col, "", a, "B")
    b = node(glow, unreal.MaterialExpressionMultiply, -400, 100)
    MEL.connect_material_expressions(a, "", b, "A")
    MEL.connect_material_expressions(opa, "", b, "B")
    MEL.connect_material_property(b, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(glow)
    EAL.save_loaded_asset(glow, False)


def band(rings, n=24):
    """Pas mezi kruhy (polomer, vyska, jas)"""
    s = Shape()
    for (r0, z0, c0), (r1, z1, c1) in zip(rings, rings[1:]):
        for k in range(n):
            p = [(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z) for r, z, j in ((r0, z0, k), (r0, z0, k + 1), (r1, z1, k + 1), (r1, z1, k))]
            for ids, cols in (((0, 1, 2), (c0, c0, c1)), ((0, 2, 3), (c0, c1, c1))):
                s.tri(*[p[i] for i in ids], (0, 0, 0), (0, 0, 1))
                if len(s.c) >= 3 and s.v[-3] == p[ids[0]]:
                    order = [ids[[p[i] for i in ids].index(v)] for v in s.v[-3:]]
                    s.c[-3:] = [(cols[ids.index(i)],) * 3 for i in order]
    return s


ring = mesh_asset(band([(62, 0, 0.0), (92, 2, 1.0), (100, 14, 0.0)]), f"{FX}/SM_Ring", glow)
beam = mesh_asset(band([(70, 0, 1.0), (70, 120, 0.55), (70, 420, 0.0)], 16), f"{FX}/SM_Beam", glow)

# --- zvirata z prepare_animals.py
ZOO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Zvirata")
unreal.load_module("SkeletalMeshEditor")
SKES = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) or unreal.get_default_object(unreal.SkeletalMeshEditorSubsystem)
link = MEL.connect_material_expressions

fur, new = fresh("M_Fur", R, unreal.Material, unreal.MaterialFactoryNew())
if new:
    # chlupy jsou karty s vyrezem v pruhlednosti barevne textury
    fur.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    fur.set_editor_property("two_sided", True)
    fur.set_editor_property("used_with_skeletal_mesh", True)
    d = node(fur, unreal.MaterialExpressionTextureSampleParameter2D, -900, 0, parameter_name="Color", texture=texture(f"{ZOO}/T_vlk_D.png", "T_vlk_D", "color", R))
    n = node(fur, unreal.MaterialExpressionTextureSampleParameter2D, -900, 300, parameter_name="Normal", texture=texture(f"{ZOO}/T_vlk_N.png", "T_vlk_N", "normal", R), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    tint = node(fur, unreal.MaterialExpressionVectorParameter, -900, 600, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1))
    mul = node(fur, unreal.MaterialExpressionMultiply, -500, 0)
    link(d, "RGB", mul, "A")
    link(tint, "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(d, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    MEL.connect_material_property(n, "RGB", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(node(fur, unreal.MaterialExpressionConstant, -300, 500, r=0.8), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(node(fur, unreal.MaterialExpressionConstant, -300, 600, r=0.25), "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(fur)
    EAL.save_loaded_asset(fur, False)


def coat(name, source, tint=(1, 1, 1)):
    inst = instance(f"MI_{name}", R, fur, tint)
    for param, short, kind in (("Color", "D", "color"), ("Normal", "N", "normal")):
        MEL.set_material_instance_texture_parameter_value(inst, param, texture(f"{ZOO}/T_{source}_{short}.png", f"T_{source}_{short}", kind, R))
    MEL.update_material_instance(inst)
    EAL.save_loaded_asset(inst, False)
    return inst


def animal(name):
    """Model a jeho animace {Idle, Walk, Run, Attack1, Attack2, Die}"""
    folder = f"{R}/{name}"
    if not EAL.does_directory_exist(folder):
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=True, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=True, create_physics_asset=False,
                         mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, automated_import_should_detect_type=False).items():
            ui.set_editor_property(k, v)
        run_import(f"{ZOO}/{name}.fbx", folder, name, ui)
        EAL.save_directory(folder, False, True)
    things = [unreal.load_asset(p) for p in EAL.list_assets(folder)]
    mesh = next(a for a in things if isinstance(a, unreal.SkeletalMesh))
    if SKES.get_lod_count(mesh) < 3:
        SKES.regenerate_lod(mesh, 3, False, False)
        EAL.save_loaded_asset(mesh, False)
    clips = {a.get_name().split("_")[-1]: a for a in things if isinstance(a, unreal.AnimSequence)}
    b = mesh.get_bounds()
    out(name, "vrcholu", *(SKES.get_num_verts(mesh, i) for i in range(SKES.get_lod_count(mesh))), "stred", *(round(v) for v in b.origin.to_tuple()), "polomery", *(round(v) for v in b.box_extent.to_tuple()), *(f"{k}:{a.get_play_length():.2f}" for k, a in clips.items()))
    return mesh, clips


# --- mereni animaci, aby nohy neklouzaly a rana dopadla, kdyz je videt
APE = unreal.AnimPoseExtensions
WORLD = unreal.AnimPoseSpaces.WORLD


def track(clip, bones, fps):
    """Poloha kosti v kazdem snimku"""
    opt = unreal.AnimPoseEvaluationOptions()
    n = max(2, int(clip.get_play_length() * fps))
    poses = [APE.get_anim_pose_at_time(clip, min(i / fps, clip.get_play_length() - 0.001), opt) for i in range(n)]
    return [[APE.get_bone_pose(p, b, WORLD).translation for b in bones] for p in poses]


def pace(clip, feet, fps=60):
    """Rychlost chodidel dozadu (modely koukaji do +Y), kdyz jsou u zeme"""
    t = track(clip, feet, fps)
    low = [sorted(f[i].z for f in t)[len(t) // 3] for i in range(len(feet))]
    speeds = sorted((p[i].y - q[i].y) * fps for p, q in zip(t, t[1:]) for i in range(len(feet)) if p[i].z <= low[i] and q[i].z <= low[i])
    return speeds[len(speeds) // 2]


def moves(idle, walk, run, feet, scale=1.0, air=None):
    d = dict(idle=idle, walk=walk, run=run, air=air, walk_speed=(pace(walk, feet) if walk else 100) * scale, run_speed=pace(run, feet) * scale)
    out("pohyb", run.get_path_name().split(".")[-1], "chuze", round(d["walk_speed"]), "beh", round(d["run_speed"]))
    return d


# --- tabulka monster: novy druh = novy radek
def look(mesh, half, mesh_scale, move, attacks, windup, hit, death, material=None):
    names = dict(idle="Idle", walk="Walk", run="Run", air="Air", walk_speed="WalkSpeed", run_speed="RunSpeed")
    return {"SkeletalMesh": ref(mesh), "HalfHeight": half, "MeshScale": mesh_scale, "Moves": {names[k]: v if isinstance(v, float) else ref(v) for k, v in move.items()},
            "Attacks": [ref(a) for a in attacks], "WindupTime": windup, "Hit": ref(hit), "Death": ref(death), "Material": ref(material)}


def beast(name, half, scale, attacks, windup, material):
    mesh, clips = animal(name)
    feet = [f"bip01_{s}_{b}" for s in "lr" for b in ("foot", "hand")]
    return look(mesh, half, scale, moves(clips["Idle"], clips["Walk"], clips["Run"], feet, scale), [clips[a] for a in attacks], windup, None, clips["Die"], material)


def hero(mesh, folder, idle, run, attacks, windup, hit, death, half, scale):
    clip = lambda n: unreal.load_asset(f"{folder}/Animations/{n}")
    missing = [n for n in (idle, run, *attacks, hit, death) if not clip(n)]
    if missing:
        raise RuntimeError(f"{folder}: chybi {missing}")
    return look(unreal.load_asset(mesh), half, scale, moves(clip(idle), None, clip(run), ["foot_l", "foot_r"], scale), [clip(n) for n in attacks], windup, clip(hit), clip(death))


NARBASH, GRUX = "/Game/ParagonNarbash/Characters/Heroes/Narbash", "/Game/ParagonGrux/Characters/Heroes/Grux"
grux_skin = next(p.split(".")[0] for p in EAL.list_assets(f"{GRUX}/Skins", True) if p.endswith(".GruxWarchief"))
grux = lambda mesh: hero(mesh, GRUX, "Idle", "Jog_Fwd", ("PrimaryAttack_LA", "PrimaryAttack_RA"), 0.25, "HitReact_Front", "Death_A", 100, 0.9)
MINIONS = "/Game/ParagonMinions/Characters"
# modry minion z jeho vlastnich textur prebarveny na zuhelnatelou skalu; co na nem svitilo modre, je lava
demon = fresh("M_LavovyDemon", FX, unreal.Material, unreal.MaterialFactoryNew())[0]
MEL.delete_all_material_expressions(demon)
demon.set_editor_property("used_with_skeletal_mesh", True)
skin, bump = (node(demon, unreal.MaterialExpressionTextureSample, -900, y, texture=unreal.load_asset(f"{MINIONS}/Minions/Dusk_Minions/Textures/Melee/T_Minion_Dusk_Melee_Core_{k}"), sampler_type=kind)
              for y, k, kind in ((0, "COL", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), (300, "N", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)))
MEL.connect_material_property(bump, "RGB", unreal.MaterialProperty.MP_NORMAL)
MEL.connect_material_property(custom(demon, "return dot(C, float3(0.3, 0.59, 0.11)) * float3(0.62, 0.46, 0.40);", F3, {"C": (skin, "RGB")}), "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(custom(demon, """struct N { float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5); }
 float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); } } q;
float crack = pow(1 - abs(q.n(U * 26 + q.n(U * 9) * 3) * 2 - 1), 9);
float hot = saturate((C.b - C.r) * 5 - 0.25) * 0.8 + crack * 0.9;
return float3(3.4, 0.62, 0.06) * hot * (0.8 + 0.3 * sin(View.GameTime * 2.1 + U.y * 20));""", F3, {"C": (skin, "RGB"), "U": (node(demon, unreal.MaterialExpressionTextureCoordinate, -900, 600), "")}), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.connect_material_property(node(demon, unreal.MaterialExpressionConstant, -300, 500, r=0.62), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(demon)
EAL.save_loaded_asset(demon, False)
lane = lambda mesh, scale: hero(f"{MINIONS}/Minions/Dusk_Minions/Meshes/{mesh}", f"{MINIONS}/Minions/Down_Minions", "Melee/NonCombat_Idle", "Melee/Combat_JogFwd", ("Melee/Attack_A_SetA", "Melee/Attack_B_SetA", "Melee/Attack_C_SetA"), 0.3, "Melee/HitReact_Front", "Melee/Death_A", 92, scale)
grux_look = lambda name: grux(next(p.split(".")[0] for p in EAL.list_assets(f"{GRUX}/Skins", True) if p.endswith("." + name)))
rows = [
    # radek, jmeno, zivot, utok, obrana, rychlost, dosah, prodleva, velikost, odhozeni, XP, Yang, mec, sance, vzhled
    ("Wolf", "Vlk", 50, 9, 0, 460, 150, 1.6, 1.0, 1.0, 15, 12, "", 0, beast("vlk", 45, 0.65, ("Attack1",), 0.3, coat("Wolf", "vlk"))),
    ("AlphaWolf", "Vůdce smečky", 110, 13, 1, 500, 150, 1.4, 1.35, 0.7, 34, 30, "Moon", 0.03, beast("vlk", 45, 0.65, ("Attack1",), 0.3, coat("AlphaWolf", "vudce"))),
    ("Tiger", "Bílý tygr", 85, 15, 1, 540, 170, 1.3, 1.1, 0.8, 30, 24, "", 0, beast("tygr", 50, 0.62, ("Attack1", "Attack2"), 0.6, coat("Tiger", "tygr"))),
    # radky Boar a Bear si nechaly jmeno z mapy, realisticky divocak ani medved zdarma nebyl
    ("Boar", "Divoký buvol", 80, 11, 2, 420, 190, 1.8, 1.0, 0.5, 22, 18, "", 0, beast("buvol", 65, 0.8, ("Attack1",), 0.42, coat("Boar", "buvol"))),
    ("Bear", "Černý levhart", 150, 16, 2, 480, 170, 1.6, 1.3, 0.5, 42, 36, "Moon", 0.04, beast("tygr", 50, 0.62, ("Attack1", "Attack2"), 0.6, coat("Bear", "tygr", (0.06, 0.055, 0.06)))),
    ("Orc", "Skřet", 100, 14, 2, 430, 180, 1.8, 1.0, 0.7, 36, 34, "Moon", 0.04,
     hero(f"{NARBASH}/Meshes/Narbash", NARBASH, "Idle_combat", "Jog_Fwd", ("Primary_Swing1_Medium", "Primary_Swing2_Medium", "Primary_Swing3_Medium"), 0.3, "HitReact_Front", "Death_Fwd", 95, 0.85)),
    ("OrcFighter", "Skřetí bojovník", 140, 17, 3, 450, 190, 1.6, 1.1, 0.5, 50, 50, "Greatsword", 0.04, grux(f"{GRUX}/Meshes/Grux")),
    ("OrcChief", "Skřetí náčelník", 900, 24, 5, 400, 200, 1.7, 1.6, 0.05, 420, 600, "Greatsword", 0.6, grux(grux_skin)),
    # nova mista: bazina, udoli padlych, souteska, spalena zem, chram tisice bran
    ("Raptor", "Bažinný ještěr", 95, 14, 1, 560, 180, 1.4, 1.0, 0.7, 34, 30, "Moon", 0.05,
     hero(f"{MINIONS}/Buff/Buff_Black/Meshes/Buff_Black", f"{MINIONS}/Buff/Buff_Black", "Idle", "Run_FWD", ("BiteAttack_A", "BiteAttack_B"), 0.45, "HitReaction_FWD", "Death_front", 82, 0.7)),
    ("Samurai", "Padlý samuraj", 125, 17, 3, 460, 190, 1.4, 1.0, 0.6, 52, 48, "Greatsword", 0.05, lane("Minion_Lane_Melee_Dusk", 1.1)),
    ("Golem", "Kamenný golem", 210, 21, 6, 360, 210, 2.0, 1.0, 0.25, 72, 60, "Greatsword", 0.05,
     hero(f"{MINIONS}/Buff/Buff_Red/Meshes/Buff_Red", f"{MINIONS}/Buff/Buff_Red", "Idle", "Run_Fwd", ("Attack_Punch_01", "Attack_Punch_02"), 0.5, "Hit_Front", "Death_Fwd", 112, 0.95)),
    ("Demon", "Lávový démon", 150, 20, 4, 480, 190, 1.3, 1.0, 0.5, 64, 62, "Greatsword", 0.06, dict(lane("Minion_Lane_Melee_Core_Dusk", 1.15), Material=ref(demon))),
    ("Shogun", "Rohatý šógun", 1100, 26, 6, 430, 240, 1.6, 1.15, 0.05, 520, 900, "Greatsword", 1.0,
     hero(f"{MINIONS}/Minions/Dusk_Minions/Meshes/Minion_Lane_Super_Dusk", f"{MINIONS}/Minions/Down_Minions", "Super/Idle", "Super/Combat_Jog_Fwd_Alt", ("Super/Attack_A_Dusk", "Super/Attack_B_Dusk", "Super/Attack_C_Dusk"), 0.45, "Super/Hit_React_Front", "Super/Death_Front", 125, 1.05)),
    ("FireLord", "Pán ohně", 1500, 30, 7, 420, 230, 1.6, 1.8, 0.03, 800, 1500, "Greatsword", 1.0, grux_look("GruxMolten")),
    ("Kirin", "Kirin, strážce bran", 1300, 28, 6, 460, 230, 1.4, 1.7, 0.03, 700, 1300, "Greatsword", 1.0, grux_look("GruxQilin")),
]
keys = ("Name", "DisplayName", "HP", "Attack", "Defense", "Speed", "AttackRange", "AttackCooldown", "Scale", "Knockback", "XP", "Yang", "WeaponDrop", "WeaponDropChance")
data = [{**dict(zip(keys, r)), **r[-1]} for r in rows]
f = unreal.DataTableFactory()
f.set_editor_property("struct", unreal.MonsterRow.static_struct())
table, _ = fresh("DT_Monsters", R, unreal.DataTable, f)
problems = unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(table, json.dumps(data))
out("table filled", problems)
EAL.save_loaded_asset(table, False)

# --- mece z prepare_swords.py; tvar z postavy, material z balicku
GREY = "/Game/ParagonGreystone/Characters/Heroes/Greystone"
SWORDS = os.path.join(os.path.dirname(ZOO), "Mece")
skins = {p.split(".")[-1]: p.split(".")[0] for p in EAL.list_assets(f"{GREY}/Skins", True)}
warrior = unreal.load_asset(f"{GREY}/Meshes/Greystone")
swords = {}
# svitici cepel z balicku je na samostatnem modelu neviditelna, dostane vlastni mesicni zar
moonlight, _ = fresh("MI_MesicniCepel", "/Game/Metin/Weapons", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
MEL.set_material_instance_parent(moonlight, glow)
MEL.set_material_instance_vector_parameter_value(moonlight, "Color", unreal.LinearColor(0.35, 1.1, 2.6, 1.0))
EAL.save_loaded_asset(moonlight, False)
for row, name, owner in (("Novice", "Rytirsky", warrior), ("Moon", "Zarivy", unreal.load_asset(skins["Greystone_Novaborn"])), ("Greatsword", "Hruby", unreal.load_asset(skins["Greystone_Tough"]))):
    path = f"/Game/Metin/Weapons/SM_Mec_{name}"
    if not EAL.does_asset_exist(path):
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH, automated_import_should_detect_type=False).items():
            ui.set_editor_property(k, v)
        ui.static_mesh_import_data.set_editor_property("auto_generate_collision", False)
        ui.static_mesh_import_data.set_editor_property("combine_meshes", True)
        run_import(f"{SWORDS}/{name}.fbx", "/Game/Metin/Weapons", f"SM_Mec_{name}", ui)
    mesh = unreal.load_asset(path)
    mats = {str(m.material_slot_name): m.material_interface for m in owner.materials}
    for i, slot in enumerate(mesh.static_materials):
        key_ = str(slot.material_slot_name)
        found = moonlight if "Energy" in key_ else next((m for n, m in mats.items() if key_.startswith(n)), None)
        out("mec", name, key_, "->", found.get_name() if found else "CHYBI")
        mesh.set_material(i, found)
    EAL.save_loaded_asset(mesh, False)
    b = mesh.get_bounds()
    out("mec", name, "vyska", round(b.origin.z - b.box_extent.z), round(b.origin.z + b.box_extent.z))
    swords[row] = mesh
weapons = unreal.load_asset("/Game/Metin/Weapons/DT_Weapons")
rows_ = json.loads(unreal.DataTableFunctionLibrary.export_data_table_to_json_string(weapons))
for r in rows_:
    r["Mesh"] = ref(swords[r["Name"]])
    out("zbran", r["Name"], r["DisplayName"], r["Damage"], r["Reach"], r["AttackSpeed"])
out("weapons filled", unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(weapons, json.dumps(rows_)))
EAL.save_loaded_asset(weapons, False)

# mec lezi v ruce presne tam, kde byl puvodni
grip = json.load(open(f"{SWORDS}/uchop.json"))
vec = lambda k: unreal.Vector(*grip[k])
bone = APE.get_ref_bone_pose(APE.get_reference_pose(warrior.get_editor_property("skeleton")), "sword_bottom", WORLD)
frame = unreal.Transform(vec("origin"), unreal.MathLibrary.make_rot_from_zx(vec("z"), vec("x")))
out("uchop, vzdalenost od kosti", round((bone.translation - vec("origin")).length(), 2), "osa y sedi", round(unreal.MathLibrary.get_right_vector(frame.rotation.rotator()).dot(vec("y")), 3))
held = unreal.MathLibrary.make_relative_transform(frame, bone)
held.scale3d = unreal.Vector(1, 1, 1)


def clip(n):
    return unreal.load_asset(f"{GREY}/Animations/{n}")


def hit(name, at, then, rate=1.0, lunge=90.0):
    m = unreal.AttackMove()
    for k, v in dict(animation=clip(name), hit_time=at, next_time=then, rate=rate, lunge=lunge).items():
        m.set_editor_property(k, v)
    return m


stance = unreal.MoveSet()
# klus prechazi do sprintu, takze delka kroku sedi na rychlost a nohy neklouzou
for k, v in dict(moves(clip("Idle"), clip("Jog_Fwd"), clip("TravelMode_Fwd"), ["foot_l", "foot_r"], 1.0, clip("Jump_Fall")),
                 run_left=clip("TravelMode_Fwd_Circle_Left"), run_right=clip("TravelMode_Fwd_Circle_Right"), stop=clip("Jog_Fwd_Stop"), land=clip("Jump_Recovery"), take_off=[clip("Jump_Start"), clip("Jump_Apex")]).items():
    stance.set_editor_property(k, v)
fighter = dict(moves=stance, combo=[hit("Attack_A_Med", 0.26, 0.45, 1.2), hit("Attack_B_Med", 0.24, 0.46, 1.2), hit("Attack_C_Med", 0.27, 0.5, 1.2), hit("Attack_PrimaryC", 0.62, 1.0, 1.4, 140.0)],
               skill_moves=[hit("Cast", 0.1, 0.6), hit("Ability_E", 0.55, 1.0, 1.2), hit("Jump_Melee", 0.27, 0.6), hit("Ability_R", 0.88, 1.3, 1.6)],
               death_animation=clip("Death"), weapon_bone="sword_bottom", weapon_grip=held, hidden_bone="sword_bottom", use_controller_rotation_yaw=False)

# --- ovladani
IN = "/Game/Metin/Input"
imc = unreal.load_asset("/Game/Variant_Combat/Input/IMC_Combat")


def key(n):
    k = unreal.Key()
    k.import_text(n)
    return k


def action(name, *names):
    a, _ = fresh(name, IN, unreal.InputAction, unreal.InputAction_Factory() if hasattr(unreal, "InputAction_Factory") else None)
    imc.unmap_all_keys_from_action(a)
    for n in names:
        imc.map_key(a, key(n))
    return a


# R patrilo prepnuti strany kamery, ted je to lektvar many
imc.unmap_all_keys_from_action(unreal.load_asset("/Game/Variant_Combat/Input/Actions/IA_ToggleCameraSide"))
skills = [action(f"IA_Skill{i + 1}", *k) for i, k in enumerate((("One", "NumPadOne"), ("Two", "NumPadTwo"), ("Three", "NumPadThree"), ("Four", "NumPadFour")))]
hp, mp, pick, menu = action("IA_HealthPotion", "Q"), action("IA_ManaPotion", "R"), action("IA_PickUp", "Z", "E"), action("IA_Menu", "Escape", "O")
menu.set_editor_property("trigger_when_paused", True)
# sablona hlasila jen stisk a pusteni, drzeni tlacitka by se nepoznalo; skok v ni nemel klavesu
slash, jump = unreal.load_asset("/Game/Variant_Combat/Input/Actions/IA_ComboAttack"), unreal.load_asset("/Game/Input/Actions/IA_Jump")
for a in (slash, jump):
    a.set_editor_property("triggers", [])
    EAL.save_loaded_asset(a, False)
imc.unmap_all_keys_from_action(jump)
imc.map_key(jump, key("SpaceBar"))
for a in (*skills, hp, mp, pick, menu, imc):
    EAL.save_loaded_asset(a, False)


B = "/Game/Variant_Combat/Blueprints"
pc = bp(f"{B}/BP_CombatPlayerController", skill_actions=skills, health_potion_action=hp, mana_potion_action=mp, pick_up_action=pick, menu_action=menu)
bp(f"{B}/BP_CombatGameMode", monster_table=table, glow_material=glow, ring_mesh=ring, beam_mesh=beam)
char = unreal.get_default_object(unreal.load_asset(f"{B}/BP_CombatCharacter").generated_class())
move = char.get_editor_property("character_movement")
# hrdina se otaci podle chuze, ne s kamerou
move.set_editor_property("orient_rotation_to_movement", True)
# rozbeh i dobrzdeni trvaji kousek, jinak postava vypada jako stroj
for k, v in dict(rotation_rate=unreal.Rotator(0, 0, 600), max_walk_speed=600.0, max_acceleration=1800.0, ground_friction=6.0, use_separate_braking_friction=True, braking_friction=0.5, braking_deceleration_walking=2200.0,
                 jump_z_velocity=620.0, gravity_scale=1.4, air_control=0.35).items():
    move.set_editor_property(k, v)
# zivot je ted na spodni liste, ukazatel nad hlavou by jen prekazel
char.get_editor_property("life_bar").set_editor_property("hidden_in_game", True)
char.get_editor_property("mesh").set_editor_property("skeletal_mesh_asset", warrior)
char.get_editor_property("mesh").set_editor_property("override_materials", [])
# dotykove ovladani ze sablony volalo funkce, ktere uz v C++ nejsou
shell = unreal.load_asset(f"{B}/BP_CombatCharacter")
for i in unreal.BlueprintEditorLibrary.list_implemented_interfaces(shell) if hasattr(unreal.BlueprintEditorLibrary, "list_implemented_interfaces") else [unreal.load_asset(p.split(".")[0]).generated_class() for p in EAL.list_assets("/Game/Variant_Combat", True) if p.endswith(".BPI_TouchInterface_Combat")]:
    out("rozhrani pryc", i, unreal.BlueprintEditorLibrary.remove_implemented_interface(shell, i))
unreal.BlueprintEditorLibrary.remove_unused_nodes(shell)
char = bp(f"{B}/BP_CombatCharacter", **fighter)
out("walk speed", char.get_editor_property("character_movement").get_editor_property("max_walk_speed"), "hp", char.get_editor_property("stats").get_editor_property("max_hp"))
out("hud", pc.get_editor_property("hud_widget_class"), "skills", len(pc.get_editor_property("skill_actions")))
for m in imc.get_editor_property("mappings") if hasattr(imc, "mappings") else []:
    out("key", m.get_editor_property("action").get_name(), m.get_editor_property("key").export_text())
out("done")