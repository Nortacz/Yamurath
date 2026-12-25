"""Vyrizne mece z postav Greystone do samostatnych modelu: rukojet v pocatku, cepel nahoru (Z), plocha cepele kolmo na X.
blender -b --factory-startup --disable-autoexec --python prepare_swords.py -- <slozka s g_*.fbx>
Kam mec v ruce patri, zapise do Zdroje/Prevedeno/Mece/uchop.json (souradnice Unrealu)."""
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

SRC = sys.argv[sys.argv.index("--") + 1]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Mece")
os.makedirs(OUT, exist_ok=True)
BONES = {"sword_bottom", "sword_top"}

for source, name in (("g_zaklad", "Rytirsky"), ("g_Greystone_Tough", "Hruby"), ("g_Greystone_Novaborn", "Zarivy")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f"{SRC}/{source}.fbx")
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    o = next(o for o in bpy.data.objects if o.type == "MESH" and ("LOD" not in o.name or o.name.endswith("LOD0")))
    low, top = ((arm.matrix_world @ arm.data.bones[b].matrix_local).translation * 100 for b in ("sword_bottom", "sword_top"))
    mine = {g.index for g in o.vertex_groups if g.name in BONES}
    keep = {v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in mine) > 0.5}
    slots = sorted({p.material_index for p in o.data.polygons if all(i in keep for i in p.vertices)})
    world = o.matrix_world.copy()
    o.modifiers.clear()
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
    o.data.transform(Matrix.Scale(100, 4) @ world)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    for v in o.data.vertices:
        v.select = v.index not in keep
    for x in (*o.data.edges, *o.data.polygons):
        x.select = not all(i in keep for i in x.vertices)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.context.tool_settings.mesh_select_mode = (True, False, False)
    bpy.ops.mesh.delete(type="VERT")
    bpy.ops.object.mode_set(mode="OBJECT")
    p = np.array([v.co[:] for v in o.data.vertices])
    # osa cepele jde z rukojeti ke spicce, nejtensi smer je plocha
    z = (top - low).normalized()
    flat = p - np.outer((p - low) @ np.array(z), z) - np.array(low)
    x = Vector(np.linalg.svd(flat - flat.mean(0), full_matrices=False)[2][1])
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    frame = Matrix((x, y, z)).transposed().to_4x4()
    frame.translation = low
    o.data.transform(frame.inverted())
    p = np.array([v.co[:] for v in o.data.vertices])
    print("MEC", name, "vrcholu", len(p), "materialy", [o.material_slots[i].name for i in slots], "od", p.min(0).round().tolist(), "do", p.max(0).round().tolist())
    if name == "Rytirsky":
        flip = lambda v: [round(v.x, 5), round(-v.y, 5), round(v.z, 5)]
        json.dump(dict(origin=flip(low), x=flip(x), y=flip(-y), z=flip(z)), open(f"{OUT}/uchop.json", "w"))
    for v in list(o.vertex_groups):
        o.vertex_groups.remove(v)
    o.name = o.data.name = "SM_Mec_" + name
    bpy.context.scene.unit_settings.scale_length = 0.01
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=f"{OUT}/{name}.fbx", use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", path_mode="STRIP", bake_anim=False)
