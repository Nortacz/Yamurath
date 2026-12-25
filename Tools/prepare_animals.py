"""Prevede stazena zvirata do ciste kostry pro hru (centimetry, pocatek mezi tlapami) a zjednodusi je. Vysledek jde do Zdroje/Prevedeno/Zvirata:
blender -b --factory-startup --disable-autoexec --python prepare_animals.py -- vlk"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

NAME = sys.argv[sys.argv.index("--") + 1]
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje")
OUT = os.path.join(ROOT, "Prevedeno", "Zvirata")
HYENA = {"Idle": "Hyenas_A15_Idle", "Walk": "Hyenas_A15_Walk", "Run": "Hyenas_A15_Run", "Attack1": "Hyenas_A15_Atk", "Attack2": "Hyenas_A15_Atk3", "Die": "Hyenas_A15_Die"}
SOURCE = {
    "vlk": (f"{ROOT}/Zvirata/Hyena_A1/FbxUE5/Hyenas_A1.Fbx", HYENA),
    "vudce": (f"{ROOT}/Zvirata/Hyena_A2/FbxUE5/Hyenas_A2.Fbx", HYENA),
    "tygr": (f"{ROOT}/Fab/Leopard Hybrid_A1-d0e9ce8d/blender/Blender/Leopard_Hybrid_A1.blend", {"Idle": "Idle1", "Walk": "Walk", "Run": "Run", "Attack1": "Atk1", "Attack2": "Atk2"}),
    "buvol": (f"{ROOT}/Zvirata/Buffalo_A1/FbxMaya/Buffalo_A1.Fbx", {"Idle": "Buffalo_A1_Idle_Motion", "Die": "Buffalo_A1_Die_Motion"}),
}
TRIANGLES, STEP = 14000, 2
os.makedirs(OUT, exist_ok=True)
path, wanted = SOURCE[NAME]
if path.endswith(".blend"):
    bpy.ops.wm.open_mainfile(filepath=path, use_scripts=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
sc = bpy.context.scene
old = next(o for o in sc.objects if o.type == "ARMATURE")
skin = next(o for o in sc.objects if o.type == "MESH")
if NAME == "buvol":
    # pohyby jsou ve zvlastnich souborech, kazdy s vlastni kopii kostry
    actions = {}
    for k, v in wanted.items():
        known = set(bpy.data.objects), set(bpy.data.actions)
        bpy.ops.import_scene.fbx(filepath=f"{os.path.dirname(path)}/{v}.Fbx")
        actions[k] = max(set(bpy.data.actions) - known[1], key=lambda a: a.frame_range[1])
        for o in set(bpy.data.objects) - known[0]:
            bpy.data.objects.remove(o)
else:
    actions = {k: next(a for a in bpy.data.actions if a.name.split("|")[-1] == v) for k, v in wanted.items()}


def log(*a):
    print("ZVIRE", NAME, *a, flush=True)


def play(action):
    old.animation_data_create()
    old.animation_data.action = action
    if hasattr(action, "slots") and action.slots:
        old.animation_data.action_slot = action.slots[0]


# --- barva s pruhlednosti a normala
mat = skin.material_slots[0].material
pics = {}
for n in mat.node_tree.nodes:
    if n.type == "TEX_IMAGE" and n.image:
        key = next((k for k in ("Diffuse", "Normal", "Opacity") if k in n.image.name), None)
        pics[key] = n.image
small = {}
for key, img in pics.items():
    img = img.copy()
    img.scale(2048, 2048)
    small[key] = np.empty(2048 * 2048 * 4, "f")
    img.pixels.foreach_get(small[key])
if "Opacity" in small:
    small["Diffuse"].reshape(-1, 4)[:, 3] = small["Opacity"].reshape(-1, 4)[:, 0]
for key, short in (("Diffuse", "D"), ("Normal", "N")):
    img = bpy.data.images.new(key, 2048, 2048, alpha=key == "Diffuse", is_data=key == "Normal")
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set(small[key])
    img.filepath_raw, img.file_format = f"{OUT}/T_{NAME}_{short}.png", "PNG"
    img.save()
log("textury", "pruhlednych bodu", round(float((small["Diffuse"].reshape(-1, 4)[:, 3] < 0.5).mean()), 3))

# --- puvodni kostra je v centimetrech, jen zmensena na setinu
old.animation_data_clear() if old.animation_data else None
TURN = Matrix.Scale(100, 4) @ old.matrix_world
old.matrix_world = TURN
sc.unit_settings.scale_length = 0.01
play(actions["Idle"])
sc.frame_set(1)
bpy.context.view_layer.update()
used = {g.name for g in skin.vertex_groups}
bones = [b for b in old.data.bones if b.name in used]
center = sum(((old.matrix_world @ old.pose.bones[b.name].matrix).translation for b in bones), Vector()) / len(bones)
old.matrix_world = Matrix.Translation((-center.x, -center.y, 0)) @ TURN
bpy.context.view_layer.update()

data = bpy.data.armatures.new("Kostra")
rig = bpy.data.objects.new("Armature", data)
old.name = "Puvodni"
rig.name = "Armature"
sc.collection.objects.link(rig)
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
root = data.edit_bones.new("root")
root.head, root.tail = (0, 0, 0), (0, 10, 0)
for b in bones:
    e = data.edit_bones.new(b.name)
    e.head, e.tail = (0, 0, 0), (0, max(1.0, min(b.length, 30.0)), 0)
    # buvol ma klidovou kostru pootocenou proti kuzi, bez TURN sedi obema druhum souboru
    e.matrix = b.matrix_local
for b in bones:
    up = b.parent
    while up and up.name not in used:
        up = up.parent
    data.edit_bones[b.name].parent = data.edit_bones[up.name] if up else root
bpy.ops.object.mode_set(mode="POSE")
for b in bones:
    c = rig.pose.bones[b.name].constraints.new("COPY_TRANSFORMS")
    c.target, c.subtarget = old, b.name

rig.animation_data_create()
baked = {}
for key, action in actions.items():
    play(action)
    first, last = (int(v) for v in action.frame_range)
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.nla.bake(frame_start=first, frame_end=last, step=STEP, only_selected=False, visual_keying=True, clear_constraints=False, use_current_action=False, bake_types={"POSE"})
    baked[key] = rig.animation_data.action
    baked[key].name = key
    rig.animation_data.action = None
    log("animace", key, "snimku", last - first + 1, "delka", round((last - first) / sc.render.fps, 2))
for b in rig.pose.bones:
    for c in list(b.constraints):
        b.constraints.remove(c)

def made(name, frames, pose):
    """Pohyb slozeny z klidove pozy: pose(cas 0..1) vrati otoceni kosti kolem pricne osy ve stupnich a posun celeho tela"""
    rig.animation_data.action = baked["Idle"]
    if hasattr(baked["Idle"], "slots"):
        rig.animation_data.action_slot = baked["Idle"].slots[0]
    sc.frame_set(1)
    rest = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    rig.animation_data.action = None
    order = [b.name for b in bones]
    for f in range(0, frames + 1, STEP):
        for b in rig.pose.bones:
            b.matrix_basis = rest.get(b.name, Matrix.Identity(4))
        turns, shift = pose(f / frames)
        rig.pose.bones["root"].matrix = Matrix.Translation(shift) @ rig.pose.bones["root"].matrix
        for n in order:
            if turns.get(n):
                bpy.context.view_layer.update()
                b = rig.pose.bones[n]
                b.matrix = Matrix.Translation(b.head) @ Matrix.Rotation(math.radians(turns[n]), 4, "X") @ Matrix.Translation(-b.head) @ b.matrix
        for b in rig.pose.bones:
            b.rotation_mode = "QUATERNION"
            for path_ in ("location", "rotation_quaternion", "scale"):
                b.keyframe_insert(path_, frame=f + 1)
    baked[name] = rig.animation_data.action
    baked[name].name = name
    rig.animation_data.action = None
    log("animace", name, "vyrobena, delka", round(frames / sc.render.fps, 2))


if NAME == "buvol":
    def gait(swing, lift, phase, bob):
        def pose(t):
            turns = {}
            for leg, start in phase.items():
                p = (t + start) % 1
                angle, up = -swing * math.cos(2 * math.pi * p), lift * max(0.0, -math.sin(2 * math.pi * p))
                side, hind = leg
                names = ("thigh", "calf", "horselink", "foot") if hind else ("upperarm", "forearm", "hand")
                bend = (angle, 0.8 * up, -1.1 * up, 0.9 * up) if hind else (angle, -0.5 * up, 1.4 * up)
                turns.update({f"bip01_{side}_{n}": a for n, a in zip(names, bend)})
            turns["bip01_neck"] = 4 * math.sin(4 * math.pi * t)
            return turns, Vector((0, 0, bob * math.cos(4 * math.pi * t)))
        return pose

    def butt(t):
        # skloni hlavu, vyrazi a trhne rohy nahoru
        k = lambda *points: float(np.interp(t, *zip(*points)))
        neck = k((0, 0), (0.3, 38), (0.45, -30), (0.6, -20), (1, 0))
        return {"bip01_neck": neck, "bip01_head": 0.5 * neck, "bip01_spine1": 0.2 * neck}, Vector((0, k((0, 0), (0.3, 18), (0.45, -45), (0.6, -35), (1, 0)), k((0, 0), (0.3, -6), (0.45, 4), (1, 0))))

    made("Walk", 80, gait(17, 26, {("l", True): 0, ("l", False): 0.25, ("r", True): 0.5, ("r", False): 0.75}, 1.0))
    made("Run", 32, gait(30, 48, {("l", True): 0, ("r", False): 0.08, ("r", True): 0.5, ("l", False): 0.58}, 5.0))
    made("Attack1", 56, butt)

if "Die" not in baked:
    # autor smrt nedodal: zvire se z klidove pozy svali na bok
    a = baked["Idle"].copy()
    a.name = "Die"
    rig.animation_data.action = a
    if hasattr(a, "slots"):
        rig.animation_data.action_slot = a.slots[0]
    r = rig.pose.bones["root"]
    r.rotation_mode = "XYZ"
    curves = a.layers[0].strips[0].channelbag(a.slots[0]).fcurves
    for c in [c for c in curves if c.data_path == 'pose.bones["root"].location']:
        curves.remove(c)
    for frame, angle, z in ((1, 0, 0), (12, 12, 4), (30, 78, 40), (36, 90, 36), (42, 86, 38), (61, 88, 36)):
        r.rotation_euler, r.location = (0, math.radians(angle), 0), (0, 0, z)
        r.keyframe_insert("rotation_euler", frame=frame)
        r.keyframe_insert("location", frame=frame)
    a.frame_range = (1, 61)  # Unreal chce delku delitelnou snimkem 30 za sekundu
    a.use_frame_range = True
    baked["Die"] = a
bpy.ops.object.mode_set(mode="OBJECT")

# --- kuze
world = skin.matrix_world.copy()
skin.parent = None
skin.matrix_world = Matrix.Identity(4)
skin.data.transform(TURN @ old.matrix_world.inverted() @ world)
for m in list(skin.modifiers):
    skin.modifiers.remove(m)
for uv in list(skin.data.uv_layers)[1:]:
    skin.data.uv_layers.remove(uv)
bpy.ops.object.select_all(action="DESELECT")
skin.select_set(True)
bpy.context.view_layer.objects.active = skin
skin.data.calc_loop_triangles()
count = len(skin.data.loop_triangles)
d = skin.modifiers.new("d", "DECIMATE")
d.ratio = min(1.0, TRIANGLES / count)
bpy.ops.object.modifier_apply(modifier="d")
skin.parent = rig
skin.modifiers.new("Armature", "ARMATURE").object = rig
bpy.data.objects.remove(old)
for a in list(bpy.data.actions):
    if a not in baked.values():
        bpy.data.actions.remove(a)
skin.data.calc_loop_triangles()

# --- rychlost, pri ktere tlapy po zemi neklouzou
FEET = [b.name for b in data.bones if b.name.lower().endswith(("l_foot", "r_foot", "l_hand", "r_hand"))]
for key in ("Walk", "Run"):
    rig.animation_data.action = baked[key]
    if hasattr(baked[key], "slots"):
        rig.animation_data.action_slot = baked[key].slots[0]
    track = []
    first, last = (int(v) for v in baked[key].frame_range)
    for f in range(first, last + 1, STEP):
        sc.frame_set(f)
        track.append([rig.pose.bones[n].tail.to_tuple() for n in FEET])
    track = np.array(track)
    back = np.diff(track[..., 1], axis=0) * sc.render.fps / STEP
    low = track[:-1, :, 2] < np.quantile(track[..., 2], 0.35, axis=0)
    log("rychlost", key, "cm/s", round(float(np.median(back[low]))), "hlava", [round(v) for v in next(b for b in rig.pose.bones if b.name.lower() == "bip01_head").head])

# --- kontrola: ve vsech pohybech musi tlapy zustat u zeme a telo u pocatku
rig.animation_data.action = baked["Run"]
if hasattr(baked["Run"], "slots"):
    rig.animation_data.action_slot = baked["Run"].slots[0]
for f in (1, 11, 21):
    sc.frame_set(f)
    e = skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = np.empty(len(e.data.vertices) * 3, "f")
    e.data.vertices.foreach_get("co", a)
    a = a.reshape(-1, 3)
    log("beh snimek", f, "od", a.min(0).round().tolist(), "do", a.max(0).round().tolist())
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
skin.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(filepath=f"{OUT}/{NAME}.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                         bake_anim_step=STEP, bake_anim_simplify_factor=0.0, mesh_smooth_type="FACE", path_mode="STRIP")
log("hotovo, trojuhelniku", count, "->", len(skin.data.loop_triangles), "kosti", len(data.bones), "fps", sc.render.fps)
