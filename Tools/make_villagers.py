"""Nahraje kimona, klobouky, hul a prut z prepare_villagers.py a latky z draw_robes.py. Postavy z nich sklada make_world.py."""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lowpoly import *  # noqa: E402,F403

READY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno")
DST = "/Game/Metin/Villagers"
tough = unreal.load_asset("/Game/ParagonGreystone/Characters/Heroes/Greystone/Skins/Tough/Meshes/Greystone_Tough")
skes = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) or unreal.get_default_object(unreal.SkeletalMeshEditorSubsystem)


def fabric():
    """Tkanina: barva a zahyby z draw_robes.py, zblizka jsou videt jednotlive nite; po obrysu svetle chloupky, zlate vysivani se leskne"""
    run_import(f"{READY}/Latky/T_tkanina.png", f"{DST}/Textures", "T_tkanina")
    weave = unreal.load_asset(f"{DST}/Textures/T_tkanina")
    weave.set_editor_property("srgb", False)
    EAL.save_loaded_asset(weave, False)
    P = unreal.MaterialProperty
    mat, _ = fresh("M_Latka", DST, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    for k, v in dict(shading_model=unreal.MaterialShadingModel.MSM_CLOTH, used_with_skeletal_mesh=True).items():
        mat.set_editor_property(k, v)
    look = lambda name, asset, y, kind: node(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1000, y, parameter_name=name, texture=unreal.load_asset(asset), sampler_type=kind)  # noqa: E731
    color = look("Color", "/Game/Metin/Nature/Textures/T_drevo_D", 0, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    normal = look("Normal", "/Game/Metin/Nature/Textures/T_drevo_N", 300, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    threads = look("Weave", f"{DST}/Textures/T_tkanina", 600, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    MEL.connect_material_expressions(node(mat, unreal.MaterialExpressionTextureCoordinate, -1250, 600, u_tiling=27.0, v_tiling=23.0), "", threads, "UVs")
    value = lambda name, v, y: (node(mat, unreal.MaterialExpressionScalarParameter, -1000, y, parameter_name=name, default_value=v), "")  # noqa: E731
    pins = {"C": (color, "RGB"), "W": (threads, "RGB"), "R": value("Rough", 0.85, 900), "G": value("Gold", 0.0, 1000)}
    e = custom(mat, """float gold = G * smoothstep(1.7, 2.6, C.r / max(C.b, 0.004)) * smoothstep(0.10, 0.28, C.r);
Rough = lerp(saturate(R + 0.12 * (0.7 - W.b)), 0.34, gold);
Metal = gold;
Fuzz = C * 0.7 + 0.03;
return C * lerp(1.0, W.b * 1.42, 0.75) * lerp(1, 1.25, gold);""", F3, pins, (("Rough", F1), ("Metal", F1), ("Fuzz", F3)))
    for pin, prop in (("", P.MP_BASE_COLOR), ("Rough", P.MP_ROUGHNESS), ("Metal", P.MP_METALLIC), ("Fuzz", P.MP_SUBSURFACE_COLOR)):
        MEL.connect_material_property(e, pin, prop)
    MEL.connect_material_property(custom(mat, "return normalize(float3(N.xy + (W.xy * 2 - 1) * 0.55, N.z));", F3, {"N": (normal, "RGB"), "W": (threads, "RGB")}), "", P.MP_NORMAL)
    MEL.connect_material_property(*value("Cloth", 0.8, 1100), P.MP_CUSTOM_DATA0)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 600, r=0.35), "", P.MP_SPECULAR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    return mat


def cloth(name, color, normal=None, rough=0.85, parent="/Game/Metin/Nature/M_Object"):
    m = instance(f"MI_{name}", DST, unreal.load_asset(parent) if isinstance(parent, str) else parent, (1, 1, 1))
    for param, file, kind in (("Color", color, "color"), ("Normal", normal, "normal")):
        if file:
            MEL.set_material_instance_texture_parameter_value(m, param, texture(f"{READY}/Latky/{file}.png", file, kind, f"{DST}/Textures"))
    MEL.set_material_instance_scalar_parameter_value(m, "Glow", 0.0)
    MEL.set_material_instance_scalar_parameter_value(m, "Rough", rough)
    MEL.update_material_instance(m)
    EAL.save_loaded_asset(m, False)
    return m


woven = fabric()
robes = {n: cloth(f"roucho_{n}", f"T_roucho_{n}_D", "T_roucho_N", 0.62 if n == "kupec" else 0.85, woven) for n in ("starosta", "lovec", "mnich", "rybar", "kupec", "poustevnik")}
MEL.set_material_instance_scalar_parameter_value(robes["kupec"], "Gold", 1.0)      # hedvabi se zlatym vysivanim
EAL.save_loaded_asset(robes["kupec"], False)
stick = cloth("hul", None)
MEL.set_material_instance_texture_parameter_value(stick, "Color", unreal.load_asset("/Game/Metin/Nature/Textures/T_drevo_D"))
EAL.save_loaded_asset(stick, False)
gloves = next(m.material_interface for m in tough.materials if str(m.material_slot_name).startswith("M01"))
for name, looks in (("SK_Roucho", ((robes["starosta"], "Roucho_skin02"), (gloves, "M01_Arms_skin01"))), ("SK_Kasa", ((cloth("klobouk", "T_klobouk_D", "T_klobouk_N"), "Klobouk_skin02"),)),
                    ("SK_Hul", ((stick, "Drevo_skin02"),)), ("SK_Prut", ((stick, "Drevo_skin02"),))):
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=True, import_animations=False, import_materials=False, import_textures=False, create_physics_asset=False, skeleton=tough.skeleton, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, automated_import_should_detect_type=False).items():
        ui.set_editor_property(k, v)
    ui.skeletal_mesh_import_data.set_editor_property("update_skeleton_reference_pose", False)
    run_import(f"{READY}/Kovar/{name}.fbx", DST, name, ui)
    mesh = unreal.load_asset(f"{DST}/{name}")
    slots = [str(m.material_slot_name) for m in mesh.materials]
    mesh.set_editor_property("materials", [unreal.SkeletalMaterial(material_interface=look, material_slot_name=slot) for look, slot in looks])
    if name == "SK_Roucho":
        skes.regenerate_lod(mesh, 3, False, False)
    EAL.save_loaded_asset(mesh, False)
    out(name, "sloty", slots, "kostra", mesh.skeleton == tough.skeleton, "polomery", *(round(v) for v in mesh.get_bounds().box_extent.to_tuple()))
# duch: studena zare po obrysu pres celou postavu
ghost, _ = fresh("M_Duch", DST, unreal.Material, unreal.MaterialFactoryNew())
MEL.delete_all_material_expressions(ghost)
for k, v in dict(blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_skeletal_mesh=True).items():
    ghost.set_editor_property(k, v)
rim = node(ghost, unreal.MaterialExpressionFresnel, -800, 0, exponent=3.0, base_reflect_fraction=0.05)
MEL.connect_material_property(custom(ghost, "return float3(0.10, 0.55, 1.0) * F * (1.0 + 0.25 * sin(View.GameTime * 1.7));", F3, {"F": (rim, "")}), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(ghost)
EAL.save_loaded_asset(ghost, False)
out("HOTOVO vesnicane")
