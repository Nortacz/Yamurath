"""Nahraje kovare z prepare_smith.py: obleceni, rukavice a nacini na kostru hrdiny a animaci kovani. Hlavu a ruce pridava make_world.py z puvodnich modelu. Kdyz predloha pro Blender chybi, nejdriv ji vyveze."""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lowpoly import *  # noqa: E402,F403

READY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno")
DIR, DST = os.path.join(READY, "Kovar"), "/Game/Metin/World"
GREY = "/Game/ParagonGreystone/Characters/Heroes/Greystone"
tough, base = unreal.load_asset(f"{GREY}/Skins/Tough/Meshes/Greystone_Tough"), unreal.load_asset(f"{GREY}/Meshes/Greystone")


def export(asset, exporter):
    t = unreal.AssetExportTask()
    for k, v in dict(object=asset, filename=os.path.join(DIR, asset.get_name() + ".fbx"), automated=True, prompt=False, replace_identical=True, exporter=exporter).items():
        t.set_editor_property(k, v)
    out("vyvoz", asset.get_name(), unreal.Exporter.run_asset_export_task(t))


def bring(name, animation):
    ui = unreal.FbxImportUI()
    kind = unreal.FBXImportType.FBXIT_ANIMATION if animation else unreal.FBXImportType.FBXIT_SKELETAL_MESH
    for k, v in dict(import_mesh=not animation, import_as_skeletal=True, import_animations=animation, import_materials=False, import_textures=False, create_physics_asset=False, skeleton=tough.skeleton, mesh_type_to_import=kind, original_import_type=kind, automated_import_should_detect_type=False).items():
        ui.set_editor_property(k, v)
    if not animation:
        ui.skeletal_mesh_import_data.set_editor_property("update_skeleton_reference_pose", False)
    run_import(os.path.join(DIR, name + ".fbx"), DST, name, ui)
    return unreal.load_asset(f"{DST}/{name}")


if not os.path.exists(os.path.join(DIR, "SK_Kovar.fbx")):
    os.makedirs(DIR, exist_ok=True)
    export(tough, unreal.SkeletalMeshExporterFBX())
    export(base, unreal.SkeletalMeshExporterFBX())
    export(unreal.load_asset(f"{GREY}/Animations/Idle"), unreal.AnimSequenceExporterFBX())
    raise RuntimeError("ted spust prepare_smith.py v Blenderu")

suit = instance("MI_kovar", DST, unreal.load_asset("/Game/Metin/Nature/M_Object"), (1, 1, 1))
for param, short, kind in (("Color", "D", "color"), ("Normal", "N", "normal")):
    run_import(f"{READY}/T_kovar_{short}.png", "/Game/Metin/Nature/Textures", f"T_kovar_{short}")
    MEL.set_material_instance_texture_parameter_value(suit, param, texture(f"{READY}/T_kovar_{short}.png", f"T_kovar_{short}", kind))
MEL.set_material_instance_scalar_parameter_value(suit, "Glow", 5.0)
MEL.set_material_instance_scalar_parameter_value(suit, "Rough", 0.8)
MEL.update_material_instance(suit)
EAL.save_loaded_asset(suit, False)

smith = bring("SK_Kovar", False)
# pri opakovanem nahrani zustava v postave stary seznam materialu, proto ho cely prepsat v poradi z FBX: puvodni rukavice, usite obleceni
gloves = next(m.material_interface for m in tough.materials if str(m.material_slot_name).startswith("M01"))
smith.set_editor_property("materials", [unreal.SkeletalMaterial(material_interface=look, material_slot_name=slot) for look, slot in ((gloves, "M01_Arms_skin01"), (suit, "Obleceni_skin02"))])
box = smith.get_bounds().box_extent
# v prikazove radce podsystem neni, staci vychozi objekt (stejne jako v make_monsters.py)
skes = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) or unreal.get_default_object(unreal.SkeletalMeshEditorSubsystem)
out("stupne detailu", skes.regenerate_lod(smith, 3, False, False))
EAL.save_loaded_asset(smith, False)
move = bring("A_Kovani", True)
EAL.save_loaded_asset(move, False)
out("HOTOVO polovina rozmeru", *(round(v) for v in box.to_tuple()), "kostra", smith.skeleton == tough.skeleton, "animace", round(move.get_play_length(), 2))
