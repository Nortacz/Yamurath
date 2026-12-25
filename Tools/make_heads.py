"""Nahraje hlavy vesnicanu z prepare_heads.py a kuzi z draw_heads.py, k nim material kuze a vlasu. Na postavy je dava make_world.py."""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heads import PEOPLE  # noqa: E402
from lowpoly import *  # noqa: E402,F403

READY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Hlavy")
DST, GREY = "/Game/Metin/Villagers", "/Game/ParagonGreystone/Characters"
tough = unreal.load_asset(f"{GREY}/Heroes/Greystone/Skins/Tough/Meshes/Greystone_Tough")
skes = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) or unreal.get_default_object(unreal.SkeletalMeshEditorSubsystem)
PROP = unreal.MaterialProperty
linear = lambda c: unreal.LinearColor(*[(x / 255) ** 2.2 for x in c], 1)  # noqa: E731


def load(name, kind):
    """Obrazky se pri kazdem spusteni nahraji znovu, kuze se kresli casto"""
    full = f"{DST}/Textures/{name}"
    run_import(f"{READY}/{name}.png", f"{DST}/Textures", name)
    t = unreal.load_asset(full)
    if kind == "data":
        t.set_editor_property("srgb", False)
        t.set_editor_property("never_stream", True)
        EAL.save_loaded_asset(t, False)
        return t
    return texture(f"{READY}/{name}.png", name, kind, f"{DST}/Textures")


def begin(name, **props):
    m, _ = fresh(name, DST, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    for k, v in dict(used_with_skeletal_mesh=True, **props).items():
        m.set_editor_property(k, v)
    return m


def sample(m, name, tex, y, normal=False, **more):
    return node(m, unreal.MaterialExpressionTextureSampleParameter2D, -900, y, parameter_name=name, texture=tex, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if tex.get_editor_property("srgb") else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, **more)


strands = load("T_prameny", "data")
skins = {who: (load(f"T_hlava_{who}_D", "color"), load(f"T_hlava_{who}_N", "normal")) for who in PEOPLE}

# kuze: barva, relief s pory a leskem podle barvy; svetlo pod povrchem jako u hrdiny
skin = begin("M_Hlava", shading_model=unreal.MaterialShadingModel.MSM_SUBSURFACE_PROFILE, subsurface_profile=unreal.load_asset(f"{GREY}/Heroes/Greystone/Textures/SSP_Greystone_Skin"))
color, relief = sample(skin, "Color", skins["Starosta"][0], 0), sample(skin, "Normal", skins["Starosta"][1], 300, True)
def pore(u, v, y):
    """Fotka poru, opakovana u x v krat pres hlavu"""
    p = node(skin, unreal.MaterialExpressionTextureSample, -900, y, texture=unreal.load_asset(f"{GREY}/Global/MaterialLayers/Skin/T_Pore_Normals2"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    MEL.connect_material_expressions(node(skin, unreal.MaterialExpressionTextureCoordinate, -1200, y, u_tiling=u, v_tiling=v), "", p, "UVs")
    return p, "RGB"


pores = {"P": pore(18.0, 12.0, 600), "Q": pore(41.0, 27.0, 800)}
# v porech a ryhach je kuze tmavsi a cervenejsi
MEL.connect_material_property(custom(skin, "float deep = saturate((1 - P.z) * 2.2 + (1 - Q.z) * 1.3); return C * lerp(1, float3(0.80, 0.66, 0.62), deep);", F3, {**pores, "C": (color, "RGB")}), "", PROP.MP_BASE_COLOR)
MEL.connect_material_property(custom(skin, "return normalize(float3(N.xy + P.xy * 0.95 + Q.xy * 0.45, N.z));", F3, {**pores, "N": (relief, "RGB")}), "", PROP.MP_NORMAL)
# mastna mista jsou v pruhlednosti barvy (draw_heads.py), tmave vlasy a saze se nelesknou, pory lesk drobi
MEL.connect_material_property(custom(skin, "return clamp(lerp(0.74, 0.34, O) + 0.18 * smoothstep(0.10, 0.02, dot(C, 0.333)) + 0.45 * (1 - P.z) + 0.10 * length(Q.xy), 0.25, 0.95);", F1, {**pores, "C": (color, "RGB"), "O": (color, "A")}), "", PROP.MP_ROUGHNESS)
MEL.connect_material_property(custom(skin, "return 0.46 * saturate(1 - 2.4 * (1 - P.z));", F1, pores), "", PROP.MP_SPECULAR)
MEL.connect_material_property(node(skin, unreal.MaterialExpressionConstant, -400, 1000, r=0.8), "", PROP.MP_OPACITY)
MEL.recompile_material(skin)
EAL.save_loaded_asset(skin, False)

# vlasy a vousy: R odstin, G od korene ke konci, B stin mezi vlasy, A pruhlednost; vlakna bezi v obrazku nahoru
fur = begin("M_Prameny", shading_model=unreal.MaterialShadingModel.MSM_HAIR, blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True, dither_opacity_mask=True, opacity_mask_clip_value=0.4)
t = sample(fur, "Strands", strands, 0)
root, tip = (node(fur, unreal.MaterialExpressionVectorParameter, -900, y, parameter_name=n, default_value=unreal.LinearColor(0.02, 0.02, 0.02, 1)) for n, y in (("Root", 300), ("Tip", 500)))
MEL.connect_material_property(custom(fur, "return lerp(Root, Tip, saturate(T.r * 0.75 + T.g * 0.25)) * lerp(0.16, 1.08, T.b * T.b) * lerp(0.72, 1.18, frac(T.r * 7.31 + T.b * 3.7));", F3, {"T": (t, "RGB"), "Root": (root, ""), "Tip": (tip, "")}), "", PROP.MP_BASE_COLOR)
# u korene vlasy z kuze teprve vyrustaji a ke konci jich ubyva, jinak pramen vypada jako vystrizeny z papiru; hladky uces (prava pulka obrazku) zustava plny
MEL.connect_material_property(custom(fur, "float id = frac(T.r * 7.31 + T.b * 3.7); return A * lerp(lerp(0.2, 1.0, saturate(T.b * 2.2)) * smoothstep(0.18, 0.40, T.g + 0.14 * (id - 0.5)) * (1 - smoothstep(0.0, 0.08, T.g - lerp(0.66, 1.0, id))), 1, step(0.5, U.x));", F1,
                              {"T": (t, "RGB"), "A": (t, "A"), "U": (node(fur, unreal.MaterialExpressionTextureCoordinate, -900, 700), "")}), "", PROP.MP_OPACITY_MASK)
MEL.connect_material_property(node(fur, unreal.MaterialExpressionConstant3Vector, -400, 700, constant=unreal.LinearColor(0, -1, 0, 0)), "", PROP.MP_NORMAL)
for value, prop, y in ((0.46, PROP.MP_ROUGHNESS, 800), (0.35, PROP.MP_SPECULAR, 900), (0.4, PROP.MP_METALLIC, 1000)):
    MEL.connect_material_property(node(fur, unreal.MaterialExpressionConstant, -400, y, r=value), "", prop)
MEL.recompile_material(fur)
EAL.save_loaded_asset(fur, False)

# tmave hnede oci
slot = {str(m.material_slot_name)[:3]: m.material_interface for m in tough.materials}
eye = instance("MI_oko", DST, slot["M07"], (1, 1, 1))
for k, v in dict(IrisHueTint=(0.42, 0.20, 0.09), ScleraTint=(1.0, 0.95, 0.89)).items():
    MEL.set_material_instance_vector_parameter_value(eye, k, unreal.LinearColor(*v, 1))
MEL.set_material_instance_scalar_parameter_value(eye, "IrisBrightness", 1.7)
MEL.update_material_instance(eye)
EAL.save_loaded_asset(eye, False)

for who, (d, n) in skins.items():
    face = instance(f"MI_hlava_{who}", DST, skin, (1, 1, 1))
    for k, v in (("Color", d), ("Normal", n)):
        MEL.set_material_instance_texture_parameter_value(face, k, v)
    hair = instance(f"MI_vlasy_{who}", DST, fur, (1, 1, 1))
    for k, v in zip(("Root", "Tip"), PEOPLE[who]["hair"]):
        MEL.set_material_instance_vector_parameter_value(hair, k, linear(v))
    for m in (face, hair):
        MEL.update_material_instance(m)
        EAL.save_loaded_asset(m, False)
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=True, import_animations=False, import_materials=False, import_textures=False, create_physics_asset=False, skeleton=tough.skeleton, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, automated_import_should_detect_type=False).items():
        ui.set_editor_property(k, v)
    ui.skeletal_mesh_import_data.set_editor_property("update_skeleton_reference_pose", False)
    run_import(f"{READY}/SK_Hlava_{who}.fbx", DST, f"SK_Hlava_{who}", ui)
    mesh = unreal.load_asset(f"{DST}/SK_Hlava_{who}")
    # poradi podle vypisu prepare_heads.py, po opakovanem nahrani by jinak zustal stary seznam
    looks = [("M04_Head_skin04", face), ("M06_eyelashes_skin06", slot["M06"]), ("M07_eyeballs_skin07", eye), ("M08_eyeshadow_skin08", slot["M08"]), ("M09_eye_wetness_skin09", slot["M09"]), ("M10_TeethAndTongue_skin10", slot["M10"])]
    looks += [("Prameny_skin11", hair)] if PEOPLE[who]["style"] != "holy" else []
    mesh.set_editor_property("materials", [unreal.SkeletalMaterial(material_interface=m, material_slot_name=s) for s, m in looks])
    lods = skes.regenerate_lod(mesh, 3, False, False)
    EAL.save_loaded_asset(mesh, False)
    out(who, "stupne", lods, "kostra", mesh.skeleton == tough.skeleton, "vyska", round(mesh.get_bounds().origin.z), "oblicej", [skes.get_num_verts(mesh, i) for i in range(skes.get_lod_count(mesh))])
out("HOTOVO hlavy")
