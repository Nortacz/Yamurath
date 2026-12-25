"""Nahraje zbroje z draw_armor.py: jeden jednoduchy material, textury a pro kazdou zbroj vlastni kopii postavy. Tabulku zbroji sklada make_items.py."""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lowpoly import *  # noqa: E402,F403

READY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Zbroj")
DST, GREY = "/Game/Metin/Armor", "/Game/ParagonGreystone/Characters/Heroes/Greystone"
P, S = unreal.MaterialProperty, unreal.MaterialSamplerType
C, G = unreal.TextureCompressionSettings, unreal.TextureGroup
KINDS = {"C": (C.TC_BC7, True, G.TEXTUREGROUP_CHARACTER), "N": (C.TC_NORMALMAP, False, G.TEXTUREGROUP_CHARACTER_NORMAL_MAP), "M": (C.TC_MASKS, False, G.TEXTUREGROUP_CHARACTER_SPECULAR)}
SLOTS = {0: "Torso", 1: "Arms", 2: "Legs", 3: "Shield", 7: "Legs"}
# barva vlasu a koziny u korene, konecky jsou svetlejsi
HAIR = (0.0035, 0.0028, 0.0026)
FUR = {"Supiny": (0.030, 0.016, 0.010), "Stribro": (0.52, 0.50, 0.46), "Lev": (0.24, 0.115, 0.038), "Obsidian": (0.10, 0.012, 0.010), "Drak": (0.012, 0.016, 0.014)}


def tex(name, kind):
    run_import(f"{READY}/{name}.png", f"{DST}/Textures", name)
    t = unreal.load_asset(f"{DST}/Textures/{name}")
    packing, srgb, group = KINDS[kind]
    for k, v in dict(compression_settings=packing, srgb=srgb, lod_group=group, flip_green_channel=False).items():
        t.set_editor_property(k, v)
    EAL.save_loaded_asset(t, False)
    return t


def scratched():
    """Povrch z draw_armor.py, zblizka navic jemne skrabance v kovu; v dalce je nahradi mipmapy"""
    first = {k: tex(f"T_Zbroj_Supiny_Torso_{k}", k) for k in KINDS}
    fine = tex("T_Zbroj_skrabance", "M")
    mat, _ = fresh("M_Zbroj", DST, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    look = lambda name, t, y, kind: node(mat, unreal.MaterialExpressionTextureSampleParameter2D, -900, y, parameter_name=name, texture=t, sampler_type=kind)  # noqa: E731
    color, normal, mask, micro = look("Color", first["C"], 0, S.SAMPLERTYPE_COLOR), look("Normal", first["N"], 300, S.SAMPLERTYPE_NORMAL), look("Mask", first["M"], 600, S.SAMPLERTYPE_MASKS), look("Fine", fine, 900, S.SAMPLERTYPE_MASKS)
    MEL.connect_material_expressions(node(mat, unreal.MaterialExpressionTextureCoordinate, -1150, 900, u_tiling=9.0, v_tiling=9.0), "", micro, "UVs")
    pins = {"C": (color, "RGB"), "M": (mask, "RGB"), "F": (micro, "RGB")}
    e = custom(mat, """float metal = M.b;
Rough = saturate(M.g + (F.b - 0.5) * 0.28 * (0.35 + 0.65 * metal));
Metal = metal;
Shade = M.r;
Spec = 0.5 * saturate(0.15 + M.r);
return C * lerp(1.0, 0.72 + 0.56 * F.b, metal);""", F3, pins, (("Rough", F1), ("Metal", F1), ("Shade", F1), ("Spec", F1)))
    for pin, prop in (("", P.MP_BASE_COLOR), ("Rough", P.MP_ROUGHNESS), ("Metal", P.MP_METALLIC), ("Shade", P.MP_AMBIENT_OCCLUSION), ("Spec", P.MP_SPECULAR)):
        MEL.connect_material_property(e, pin, prop)
    bump = custom(mat, "return normalize(float3(N.xy + (F.xy - 0.5) * 0.55 * (0.3 + 0.7 * M.b), N.z));", F3, {"N": (normal, "RGB"), "F": (micro, "RGB"), "M": (mask, "RGB")})
    MEL.connect_material_property(bump, "", P.MP_NORMAL)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    return mat


def child(name, parent, **values):
    inst, _ = fresh(name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.clear_all_material_instance_parameters(inst)
    MEL.set_material_instance_parent(inst, parent)
    for k, v in values.items():
        (MEL.set_material_instance_texture_parameter_value if isinstance(v, unreal.Texture) else MEL.set_material_instance_vector_parameter_value)(inst, k, v)
    return inst


def hair(name, source, tint):
    """Vlasy a kozina z balicku, jen jina barva"""
    source = unreal.load_asset(source)
    inst = child(name, source)
    for k in MEL.get_vector_parameter_names(source):
        if str(k).startswith(("RootColor", "TipColor")):
            shade = 1.7 if str(k).startswith("Tip") else 1.0
            MEL.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*(c * shade for c in tint), 1.0))
    EAL.save_loaded_asset(inst, False)
    return inst


surface = scratched()
black = hair("MI_Vlasy_Hrdina", f"{GREY}/Materials/MIC_GreystoneHair", HAIR)
for who, fur in FUR.items():
    looks = {}
    for part in ("Torso", "Arms", "Legs", "Shield"):
        maps = {k: tex(f"T_Zbroj_{who}_{part}_{k}", k) for k in KINDS}
        looks[part] = child(f"MI_Zbroj_{who}_{part}", surface, Color=maps["C"], Normal=maps["N"], Mask=maps["M"])
        EAL.save_loaded_asset(looks[part], False)
    mane = hair(f"MI_Kozina_{who}", f"{GREY}/Materials/MIC_GreystoneFur", fur)
    path = f"{DST}/SK_Zbroj_{who}"
    mesh = unreal.load_asset(path) if EAL.does_asset_exist(path) else EAL.duplicate_asset(f"{GREY}/Meshes/Greystone", path)
    slots = mesh.get_editor_property("materials")
    for i, slot in enumerate(slots):
        new = looks.get(SLOTS.get(i)) or {6: mane, 8: black, 9: mane}.get(i)
        if new:
            slot.set_editor_property("material_interface", new)
        slots[i] = slot
    mesh.set_editor_property("materials", slots)
    EAL.save_loaded_asset(mesh, False)
    out("zbroj", who, [m.get_editor_property("material_interface").get_name() for m in mesh.get_editor_property("materials")][:10])

# mec novacka je ze stejneho modelu jako stit cervene zbroje
sword = unreal.load_asset("/Game/Metin/Weapons/SM_Mec_Rytirsky")
for i in range(len(sword.static_materials)):
    sword.set_material(i, unreal.load_asset(f"{DST}/MI_Zbroj_Supiny_Shield"))
EAL.save_loaded_asset(sword, False)
out("hotovo zbroje")
