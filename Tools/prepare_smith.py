"""Usije kovari vestu, zasteru a celenku a naanimuje kovani do smycky. Hlavu, vlasy a hole ruce ma v Unrealu z puvodnich modelu (Smith.h, Parts), tady slouzi jen k mereni.
Predlohu (Greystone.fbx, Greystone_Tough.fbx, Idle.fbx) vyveze z Unrealu make_smith.py, vysledek tamtez zase nahraje.
blender -b --factory-startup --python prepare_smith.py -- kovar
Vsechno je v centimetrech, postava kouka k -Y, chodidla v nule."""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prepare_japan import OUT, bake, blend, log, math_node, nodes, only, triangles, unwrap  # noqa: E402

DIR = f"{OUT}/Kovar"
ANVIL_TOP, ANVIL_Y = 88.0, -66.0          # vrch a stred kovadliny pred kovarem, stejne cisla ma make_world.py
rnd = random.Random(4)


def bring(name):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=f"{DIR}/{name}.fbx")
    new = [o for o in bpy.data.objects if o not in old]
    return next(o for o in new if o.type == "ARMATURE"), next((o for o in new if o.type == "MESH"), None)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.scale_length = 0.01      # import i export pak pocitaji v centimetrech jako Unreal
arm, body = bring("Greystone_Tough")
other, guide = bring("Greystone")
for o in (body, guide):
    only(o)
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.data.objects.remove(other)
rest = {b.name: arm.matrix_world @ b.matrix_local for b in arm.data.bones}


def spot(bone):
    return rest[bone].translation


# --- osa rukojeti: mec v ruce urci, jak kovar drzi kladivo
g = {v.index: v for v in body.data.vertices}
blade = np.array([g[i].co for p in body.data.polygons if p.material_index == 3 for i in p.vertices if g[i].co.x < -40 and g[i].co.y < -20])
axes = np.linalg.svd(blade - blade.mean(0), full_matrices=False)[2]
H0 = Vector(axes[0]) * (-1 if axes[0][1] > 0 else 1)
E0 = Vector(axes[1])
E0 = (E0 - H0 * E0.dot(H0)).normalized() * (-1 if E0.z > 0 else 1)
GRIP = spot("sword_bottom").copy()
log("rukojet", [round(v, 2) for v in H0], "ostri", [round(v, 2) for v in E0], "uchop", [round(v, 1) for v in GRIP])


def frame(origin, h, e):
    """Souradnice nastroje: h podel rukojeti od ruky, e smer uderu"""
    h = Vector(h).normalized()
    e = Vector(e)
    e = (e - h * e.dot(h)).normalized()
    m = Matrix((h, e, h.cross(e))).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def mirror(v):
    return Vector((-v.x, v.y, v.z))


HAND_R, HAND_L = frame(GRIP, H0, E0), frame(mirror(GRIP), mirror(H0), mirror(E0))

# --- latky a kuze -------------------------------------------------------------------


def cloth(name, color, worn, grain=0.0, bump=0.6, seam=False, bands=0.0):
    """Barva s oserem a zvlnenim; bands = obvazovane pruhy, seam = siti a ohmatany okraj podle vlastnosti okraj a podel (cm)"""
    m, t, b = nodes(name)
    pos = t.nodes.new("ShaderNodeTexCoord").outputs["Object"]

    def tex(scale, detail=4.0, distortion=0.0):
        n = t.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Distortion"].default_value = scale, detail, distortion
        t.links.new(pos, n.inputs["Vector"])
        return n.outputs["Fac"] if "Fac" in n.outputs else n.outputs[0]

    wear = math_node(t, "SMOOTH_MIN", 1.0, math_node(t, "MULTIPLY", math_node(t, "SUBTRACT", tex(0.09, 6), 0.36), 2.6), 0.1)
    c = blend(t, color, worn, wear)
    stitch = None
    if seam:
        far, along = (t.nodes.new("ShaderNodeAttribute") for _ in range(2))
        far.attribute_name, along.attribute_name = "okraj", "podel"
        far, along = far.outputs["Fac"], along.outputs["Fac"]
        # saze a mastnota: velke mekke skvrny, zadne ostre fleky
        c = blend(t, c, tuple(v * 0.35 for v in color), math_node(t, "MULTIPLY", math_node(t, "SMOOTH_MIN", 1.0, math_node(t, "MULTIPLY", math_node(t, "SUBTRACT", tex(0.045, 5), 0.42), 3.2), 0.2), 0.75))
        c = blend(t, tuple(v * 1.5 for v in worn), c, math_node(t, "MINIMUM", 1.0, math_node(t, "MULTIPLY", far, 1.4)))
        stitch = math_node(t, "MULTIPLY", math_node(t, "LESS_THAN", math_node(t, "ABSOLUTE", math_node(t, "SUBTRACT", far, 2.0)), 0.22), math_node(t, "GREATER_THAN", math_node(t, "SINE", math_node(t, "MULTIPLY", along, 3.6)), -0.35))
        c = blend(t, c, (0.42, 0.33, 0.20), stitch)
    height = math_node(t, "MULTIPLY", tex(0.07, 2, 0.35), 1.3)
    height = math_node(t, "ADD", height, math_node(t, "MULTIPLY", tex(2.2, 2), 0.10 + grain))
    if bands:
        w = t.nodes.new("ShaderNodeTexWave")
        w.bands_direction, w.wave_profile = "DIAGONAL", "SAW"
        w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = bands, 0.8
        t.links.new(pos, w.inputs["Vector"])
        height = math_node(t, "ADD", height, math_node(t, "MULTIPLY", w.outputs["Fac"], 0.35))
        c = blend(t, c, tuple(v * 0.55 for v in color), math_node(t, "GREATER_THAN", w.outputs["Fac"], 0.86))
    if stitch:
        height = math_node(t, "ADD", height, math_node(t, "MULTIPLY", stitch, 0.4))
    k = t.nodes.new("ShaderNodeBump")
    k.inputs["Strength"].default_value, k.inputs["Distance"].default_value = bump, 1.0
    t.links.new(height, k.inputs["Height"])
    t.links.new(k.outputs[0], b.inputs["Normal"])
    t.links.new(c, b.inputs["Base Color"])
    return m


INDIGO = cloth("halena", (0.012, 0.018, 0.040), (0.035, 0.050, 0.085), bump=0.35)
PANTS = cloth("kalhoty", (0.030, 0.027, 0.026), (0.065, 0.058, 0.052), bump=0.4)
LEATHER = cloth("zastera", (0.105, 0.042, 0.017), (0.19, 0.085, 0.036), grain=0.22, bump=0.45, seam=True)
LINEN = cloth("platno", (0.60, 0.55, 0.46), (0.74, 0.70, 0.62), bump=0.35)
WRAP = cloth("omotavky", (0.30, 0.25, 0.18), (0.42, 0.36, 0.28), bands=0.13)
ROPE = cloth("provaz", (0.055, 0.020, 0.012), (0.12, 0.05, 0.03), bump=0.4)
SOLE = cloth("boty", (0.040, 0.028, 0.020), (0.085, 0.060, 0.040), grain=0.3)
WOOD = cloth("topurko", (0.24, 0.13, 0.055), (0.34, 0.20, 0.09), grain=0.4)
IRON = cloth("zelezo", (0.055, 0.055, 0.062), (0.14, 0.14, 0.15), grain=0.3)
HOT = nodes("zhave")[0]
next(n for n in HOT.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (1.0, 0.10, 0.012, 1)


def make(name, verts, faces, mat):
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(v) for v in verts], [], faces)
    m.validate()
    o = bpy.data.objects.new(name, m)
    scene.collection.objects.link(o)
    m.materials.append(mat)
    m.shade_smooth()
    return o


def loft(rings, n=28):
    """Trubka z elips [(stred, vodorovny polomer, polomer do hloubky)], konce uzavrene. Osa je spojnice stredu."""
    v, f = [], []
    for i, (c, rx, ry) in enumerate(rings):
        d = (Vector(rings[min(i + 1, len(rings) - 1)][0]) - Vector(rings[max(i - 1, 0)][0])).normalized()
        side = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 0, 1))
        side = (side - d * side.dot(d)).normalized()
        deep = d.cross(side)
        v += [Vector(c) + side * rx * math.cos(a) + deep * ry * math.sin(a) for a in (k * 2 * math.pi / n for k in range(n))]
    for i in range(len(rings) - 1):
        f += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    f += [tuple(range(n))[::-1], tuple(len(v) - n + k for k in range(n))]
    return v, f


def fuse(name, shapes, mat, voxel=1.0, wrinkle=0.7, count=4000):
    """Slije trubky do jedne plochy, vyhladi, zmuchla a zjednodusi"""
    v, f = [], []
    for a, b in shapes:
        f += [tuple(i + len(v) for i in p) for p in b]
        v += a
    o = make(name, v, f, mat)
    only(o)
    for kind, values in (("REMESH", dict(mode="VOXEL", voxel_size=voxel, use_smooth_shade=True)), ("SMOOTH", dict(factor=0.5, iterations=7))):
        m = o.modifiers.new(kind, kind)
        for k, x in values.items():
            setattr(m, k, x)
        bpy.ops.object.modifier_apply(modifier=kind)
    if wrinkle:
        t = bpy.data.textures.new(name, "CLOUDS")
        t.noise_scale, t.noise_depth = 7.0, 2
        m = o.modifiers.new("zahyby", "DISPLACE")
        m.texture, m.strength = t, wrinkle * 2
        bpy.ops.object.modifier_apply(modifier="zahyby")
    m = o.modifiers.new("mene", "DECIMATE")
    m.ratio = min(1.0, count / triangles(o))
    bpy.ops.object.modifier_apply(modifier="mene")
    o.data.shade_smooth()
    return o


def limb(points, squash=1.0):
    return loft([(p[:3], p[3], p[3] * squash) for p in points])


def tree(*objs):
    v, f = [], []
    for o in objs:
        f += [tuple(i + len(v) for i in p.vertices) for p in o.data.polygons]
        v += [x.co.copy() for x in o.data.vertices]
    return BVHTree.FromPolygons(v, f)


def radius(bvh, angle, z, fallback=10.0):
    """Jak daleko od svisle osy je povrch v danem smeru; -90 stupnu = predek"""
    d = Vector((math.cos(math.radians(angle)), math.sin(math.radians(angle)), 0))
    hit = bvh.ray_cast(d * 34 + Vector((0, 0, z)), -d, 34)      # z vetsi dalky by paprsek narazil do predlokti
    return (hit[0].xy.length if hit[0] else fallback), d


def solid(o, thickness):
    only(o)
    m = o.modifiers.new("t", "SOLIDIFY")
    m.thickness, m.offset = thickness, 1.0
    bpy.ops.object.modifier_apply(modifier="t")
    return o


def band(name, bvh, path, width, offset, mat, thickness=0.5, closed=False, samples=48):
    """Pruh latky polozeny na povrch podel cesty [(uhel, vyska)]"""
    path = np.array(path, "f")
    t = np.linspace(0, len(path) - 1, samples, endpoint=not closed)
    at = np.stack([np.interp(t, range(len(path)), path[:, i]) for i in (0, 1)], 1)
    points = []
    for angle, z in at:
        r, d = radius(bvh, angle, z)
        points.append((d * (r + offset) + Vector((0, 0, z)), d))
    v, f, n = [], [], len(points)
    for i, (p, d) in enumerate(points):
        a, b = points[(i + 1) % n if closed else min(i + 1, n - 1)][0], points[i - 1 if closed else max(i - 1, 0)][0]
        side = (a - b).cross(d).normalized()
        v += [p + side * width * s + d * (0.35 if s == 0 else 0) for s in (-0.5, 0, 0.5)]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        f += [(i * 3 + k, i * 3 + k + 1, j * 3 + k + 1, j * 3 + k) for k in (0, 1)]
    return solid(make(name, v, f, mat), thickness)


def strap(name, bvh, guide, width, offset, mat, thickness=0.6, samples=40):
    """Popruh vedeny body v prostoru, prilozeny na nejblizsi misto povrchu"""
    guide = np.array(guide, "f")
    t = np.linspace(0, len(guide) - 1, samples)
    points = []
    for p in np.stack([np.interp(t, range(len(guide)), guide[:, i]) for i in range(3)], 1):
        hit, normal, _, _ = bvh.find_nearest(Vector(p))
        points.append((hit, normal))
    for _ in range(4):
        # preklenout zahyby pod popruhem
        points = [points[0]] + [((points[i - 1][0] + points[i][0] * 2 + points[i + 1][0]) / 4, (points[i - 1][1] + points[i][1] + points[i + 1][1]).normalized()) for i in range(1, samples - 1)] + [points[-1]]
    points = [(p + n * offset, n) for p, n in points]
    v = []
    for i, (p, n) in enumerate(points):
        side = (points[min(i + 1, samples - 1)][0] - points[max(i - 1, 0)][0]).cross(n).normalized()
        v += [p + side * width * k + n * (0.3 if k == 0 else 0) for k in (-0.5, 0, 0.5)]
    return solid(make(name, v, [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(samples - 1) for k in (0, 1)], mat), thickness)


L = {k: spot(k + "_l") for k in ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")}


def both(points):
    return [points, [(-p[0], *p[1:]) for p in points]]


def between(a, b, t, r):
    p = L[a].lerp(L[b], t)
    return (*p, r)


def piece(source, name, wanted):
    """Vybrane plochy puvodniho modelu i s vahami"""
    b = bmesh.new()
    b.from_mesh(source.data)
    bmesh.ops.delete(b, geom=[p for p in b.faces if not wanted(p)], context="FACES")
    m = bpy.data.meshes.new(name)
    b.to_mesh(m)
    b.free()
    for x in source.data.materials:
        m.materials.append(x)
    o = bpy.data.objects.new(name, m)
    scene.collection.objects.link(o)
    for x in source.vertex_groups:
        o.vertex_groups.new(name=x.name)
    return o


def drape(o, pins, colliders, grow, frames, bend, tension):
    """Latka se podle fyziky zmuchla a sedne na telo. Pocita se v metrech, v centimetrech by byla tezka jako olovo."""
    small, big = Matrix.Scale(0.01, 4), Matrix.Scale(100, 4)
    v, f = [], []
    for c in colliders:
        f += [tuple(i + len(v) for i in p.vertices) for p in c.data.polygons]
        v += [x.co * 0.01 for x in c.data.vertices]
    wall = make("telo_kolize", v, f, INDIGO)
    wall.modifiers.new("kolize", "COLLISION")
    wall.collision.thickness_outer = 0.004
    o.data.transform(small)
    held_ = o.vertex_groups.new(name="drzi")
    for i, w in enumerate(pins):
        if w > 0:
            held_.add([i], w, "REPLACE")
    m = o.modifiers.new("latka", "CLOTH")
    c = m.settings
    c.quality, c.mass, c.vertex_group_mass, c.shrink_min = 7, 0.3, "drzi", -grow
    c.tension_stiffness = c.compression_stiffness = tension
    c.shear_stiffness, c.bending_stiffness = tension * 0.4, bend
    c.air_damping = 4
    m.collision_settings.distance_min = 0.004
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for i in range(1, frames + 1):
        scene.frame_set(i)
    done = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.vertex_groups.clear()
    o.data = done
    done.transform(big)
    bpy.data.objects.remove(wall)
    scene.frame_set(1)


def fewer(o, count):
    only(o)
    m = o.modifiers.new("mene", "DECIMATE")
    m.ratio = min(1.0, count / triangles(o))
    bpy.ops.object.modifier_apply(modifier="mene")
    o.data.shade_smooth()


# --- co na kovari zustane z puvodnich modelu: hole ruce, hlava s vlasy
bare = piece(guide, "ruce", lambda p: p.material_index == 5)
face = piece(body, "hlava", lambda p: p.material_index >= 4)
bpy.data.objects.remove(guide)

# --- vesta: trup a kratke rukavky pritisknute na skutecna ramena
# rozmery trupu zmerene na puvodnim modelu
torso = [((0, -1.5, 86), 22.0, 16.2), ((0, -1.8, 97), 21.5, 16.2), ((0, -2.5, 106), 20.2, 15.6), ((0, -3.6, 114), 19.0, 14.9), ((0, -4.2, 122), 18.7, 14.7), ((0, -4.2, 131), 19.6, 15.2), ((0, -3.6, 141), 21.0, 15.8), ((0, -2.8, 150), 21.2, 15.2), ((0, -1.5, 157), 19.4, 13.6), ((0, 0.0, 163), 14.8, 11.4), ((0, 0.8, 167), 10.8, 9.8), ((0, 0.8, 171.5), 8.6, 8.8)]
AXIS = (L["lowerarm"] - L["upperarm"]).normalized()
caps = both([(7, 0.8, 161, 10.2), (14, 1.0, 161.5, 10.6), (*(L["upperarm"] - AXIS * 4), 10.0), (*(L["upperarm"] + AXIS * 5), 9.7), (*(L["upperarm"] + AXIS * 14), 9.8)])
vest = fuse("halena", [loft(torso, 44)] + [limb(p) for p in caps], INDIGO, 1.1, 0, 60000)
only(vest)
m = vest.modifiers.new("ven", "SHRINKWRAP")
m.target, m.wrap_method, m.wrap_mode, m.offset = bare, "NEAREST_SURFACEPOINT", "OUTSIDE", 1.2
bpy.ops.object.modifier_apply(modifier="ven")
m = vest.modifiers.new("hladit", "SMOOTH")
m.factor, m.iterations = 0.5, 4
bpy.ops.object.modifier_apply(modifier="hladit")
b = bmesh.new()
b.from_mesh(vest.data)
for s in (1, -1):
    d = Vector((AXIS.x * s, AXIS.y, AXIS.z))
    p = L["upperarm"] + AXIS * 9
    p = Vector((p.x * s, p.y, p.z))
    bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], plane_co=p, plane_no=d)
    # rovina rezu prochazi i pasem, ustrihnout se smi jen rukav
    bmesh.ops.delete(b, geom=[q for q in b.faces if (q.calc_center_median() - p).dot(d) > 0 and q.calc_center_median().x * s > 24.5 and q.calc_center_median().z > 134], context="FACES")
bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], plane_co=(0, 0, 170.5), plane_no=(0, 0, 1))
bmesh.ops.delete(b, geom=[q for q in b.faces if q.calc_center_median().z > 170.5 and abs(q.calc_center_median().x) < 9.5], context="FACES")      # jen otvor pro krk, ne vrsek ramen
bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], plane_co=(0, 0, 89), plane_no=(0, 0, -1), clear_outer=True)
b.to_mesh(vest.data)
b.free()

# zahyby: dlouhe sikme podle prekladu kimona a drobne nabrani nad opaskem a pod nim
for x in vest.data.vertices:
    p, n_ = x.co.copy(), x.normal.copy()
    slope = 0.75 if p.x * p.y < 0 else -0.75
    u, w = p.z * 0.8 + p.x * slope, p.x * 0.8 - p.z * slope * 0.8
    fold = noise.noise(Vector((u * 0.035, w * 0.16, p.y * 0.05))) + 0.4 * noise.noise(Vector((u * 0.07, w * 0.33, 7)))
    around = math.atan2(p.y + 3, p.x)
    gather = math.sin(around * 26 + 5 * noise.noise(Vector((p.x * 0.1, p.y * 0.1, 3)))) * math.exp(-abs(p.z - 114) / 6)
    x.co = p + n_ * (0.75 * fold + 0.35 * gather + 0.2)
fewer(vest, 8000)
shell = tree(vest)                            # jen vnejsi strana, popruhy by se jinak chytly i rubu
vest = solid(vest, 0.45)
log("vesta", triangles(vest))

trousers = fuse("kalhoty", [loft([((0, -2.5, 112), 16.5, 13), ((0, -2, 104), 19, 14.2), ((0, -1.8, 94), 19.5, 14.5)], 36)] + [limb(p) for p in both([(*(L["thigh"] + Vector((-1.0, 0, -6))), 12.2), between("thigh", "calf", 0.5, 11.2), (*L["calf"], 9.8), between("calf", "foot", 0.22, 9.8), between("calf", "foot", 0.42, 8.8), between("calf", "foot", 0.50, 6.6)])], PANTS, count=3600)
parts = [vest, trousers]
for k, s in enumerate((1, -1)):
    def side(points):
        return [(p[0] * s, *p[1:]) for p in points]
    parts.append(fuse(f"holen{k}", [limb(side([between("calf", "foot", 0.40, 6.7), between("calf", "foot", 0.65, 6.3), between("calf", "foot", 0.92, 5.2), between("calf", "foot", 1.02, 5.1)]))], WRAP, 0.8, 0.15, 700))
    x = L["foot"].x
    parts.append(fuse(f"bota{k}", [limb(side([(x, L["foot"].y, 16, 5.3), (x, L["foot"].y, 10, 5.6), (x, L["foot"].y - 1, 5.5, 5.4)])), limb(side([(x - 0.4, 10.5, 4.6, 3.6), (x, 6, 4.8, 4.7), (x + 0.6, -3, 4.9, 5.0), (x + 1.2, -10, 4.2, 4.9), (x + 1.5, -16, 3.3, 3.8), (x + 1.5, -19, 2.8, 2.0)]), 0.95)], SOLE, 0.7, 0.1, 900))
    # predlokti ma puvodni model jen v brneni, tady je omotane platnem az k rukavici
    parts.append(fuse(f"rukavec{k}", [limb(side([between("lowerarm", "hand", 0.30, 6.9), between("lowerarm", "hand", 0.42, 7.0), between("lowerarm", "hand", 0.62, 6.2), between("lowerarm", "hand", 0.82, 5.0), between("lowerarm", "hand", 1.0, 4.4), between("lowerarm", "hand", 1.08, 4.5)]))], WRAP, 0.6, 0.1, 1000))

surface = tree(vest)
for s in (1, -1):
    # leva pulka limce jde pres pravou, jako u kazdeho kimona
    top = 0.35 if s == 1 else 0.0
    neck = [(0, 9.6, 171), (s * 5.5, 7.5, 171), (s * 8.6, 0.5, 171), (s * 8.4, -7, 168), (s * 6.8, -13, 162), (s * 3.6, -17.5, 152), (-s * 0.8, -19.8, 141), (-s * 5, -20, 129), (-s * 8, -19.5, 118)]
    parts.append(strap(f"spodni{s}", shell, [(p[0] - s * 1.6 * (i > 1), p[1], p[2] + 1.4 * (i < 3)) for i, p in enumerate(neck)], 3.0, 0.35 + top, LINEN, 0.35))
    parts.append(strap(f"limec{s}", shell, neck, 4.4, 0.75 + top, INDIGO, 0.45))

# --- kozena zastera: siroky plat, nahore a v pase pripevneny, dal visi podle fyziky
surface = tree(vest, trousers)
rows, cols = 58, 44
levels = np.linspace(141, 56, rows)
half = np.interp(levels, [56, 90, 108, 116, 126, 141], [25, 26, 24, 21, 15, 11])
v, f = [], []
for i, z in enumerate(levels):
    for j in range(cols):
        x = (j / (cols - 1) * 2 - 1) * half[i]
        # sirka se meri po obvodu tela, ne naprimo
        a = -90 + math.degrees(x / 19.0)
        q = max(radius(surface, a + w, z)[0] for w in ((-20, -10, 0, 10, 20) if z < 106 else (-4, 0, 4))) + (2.0 if z > 106 else 2.3)
        v.append(Vector((q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), z)))
for _ in range(6):
    g_ = np.array(v).reshape(rows, cols, 3)
    g_[1:-1, 1:-1, :2] = g_[1:-1, 1:-1, :2] * 0.4 + (g_[:-2, 1:-1, :2] + g_[2:, 1:-1, :2] + g_[1:-1, :-2, :2] + g_[1:-1, 2:, :2]) * 0.15
    v = [Vector(p) for p in g_.reshape(-1, 3)]
f = [(i * cols + j, (i + 1) * cols + j, (i + 1) * cols + j + 1, i * cols + j + 1) for i in range(rows - 1) for j in range(cols - 1)]
apron = make("zastera", v, f, LEATHER)
edge_, along_ = apron.data.attributes.new("okraj", "FLOAT", "POINT"), apron.data.attributes.new("podel", "FLOAT", "POINT")
for i, z in enumerate(levels):
    for j in range(cols):
        x = (j / (cols - 1) * 2 - 1) * half[i]
        sides, ends = half[i] - abs(x), min(141 - z, z - 56)
        edge_.data[i * cols + j].value = min(sides, ends)
        along_.data[i * cols + j].value = z if sides < ends else x
drape(apron, [1.0 if z > 111 else 0.0 for z in levels for _ in range(cols)], [vest, trousers], 0.0, 45, 6.0, 40)
apron = solid(apron, 0.55)
parts.append(apron)
for s in (1, -1):
    o = strap(f"popruh{s}", shell, [(s * 9.8, -20.5, 138), (s * 9.8, -19, 150), (s * 9.8, -14, 161), (s * 10, -6, 169), (s * 10, 2, 172), (s * 8.5, 12, 163), (s * 5, 17, 150), (0, 17, 138), (-s * 8, 17, 124), (-s * 13, 15, 116)], 2.8, 1.5, LEATHER)
    for name, value in (("okraj", 1.0), ("podel", 0.0)):
        o.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", [value] * len(o.data.vertices))
    parts.append(o)
surface = tree(vest, apron)
parts.append(band("pas", surface, [(-90, 114), (0, 114.5), (90, 115), (180, 114.5), (270, 114)], 5.0, 0.35, ROPE, 0.7, True, 72))
front = -radius(surface, -90, 114)[0]
for s in (1, -1):
    parts.append(make(f"uzel{s}", *loft([((s * 1.6, front - 1.0, 114), 1.5, 0.9), ((s * 3.2, front - 1.8, 107), 1.6, 0.45), ((s * 3.9, front - 2.2, 97), 1.8, 0.4), ((s * 3.8, front - 2.0, 94), 0.9, 0.3)], 12), ROPE))
parts.append(make("uzel", *loft([((-2.6, front - 0.8, 114), 1.2, 1.3), ((0, front - 1.7, 114.3), 2.1, 1.7), ((2.6, front - 0.8, 114), 1.2, 1.3)], 14), ROPE))

# --- celenka: bily satek uvazany kolem cela pres vlasy, vzadu uzel
skull = tree(face)
n = 72
points = np.zeros((n, 3))
for k in range(n):
    a = 2 * math.pi * k / n
    d, y = Vector((math.cos(a), math.sin(a), 0)), 0.0
    for _ in range(4):
        z = 199.0 - 0.30 * (y + 11)
        hit = skull.ray_cast(Vector((0, -1.0, z)) + d * 30, -d, 30)
        q = (hit[0].xy - Vector((0, -1.0))).length if hit[0] else 9.0
        y = d.y * q - 1.0
    points[k] = q, z, a
q = points[:, 0]
q = np.median([np.roll(q, w) for w in range(-3, 4)], 0)          # jednotlive prameny vlasu celenku nenadzvednou
for _ in range(3):
    q = (np.roll(q, 1) + q * 2 + np.roll(q, -1)) / 4
v, f, m = [], [], 7
for k in range(n):
    a, z = points[k, 2], points[k, 1]
    for i in range(m):
        t = i / (m - 1) * 2 - 1
        out_ = q[k] + 0.35 + 0.35 * (1 - t * t) + 0.12 * math.sin(a * 9 + t * 5)
        v.append(Vector((out_ * math.cos(a), out_ * math.sin(a) - 1.0, z + t * 1.9)))
f = [(k * m + i, (k + 1) % n * m + i, (k + 1) % n * m + i + 1, k * m + i + 1) for k in range(n) for i in range(m - 1)]
parts.append(solid(make("celenka", v, f, LINEN), 0.35))
back = Vector((0, q[n // 4] - 0.4, points[n // 4, 1]))
parts.append(make("uzlik", *loft([(back + Vector((-1.7, 0.2, 0)), 0.9, 1.1), (back + Vector((0, 0.9, 0.1)), 1.5, 1.4), (back + Vector((1.7, 0.2, 0)), 0.9, 1.1)], 12), LINEN))
for s in (1, -1):
    parts.append(make(f"cip{s}", *loft([(back + Vector((s * 0.6, 0.9, 0)), 0.8, 0.6), (back + Vector((s * 2.2, 2.4, -2.8)), 1.5, 0.3), (back + Vector((s * 3.0, 2.6, -9)), 1.7, 0.25), (back + Vector((s * 3.6, 2.3, -14)), 1.5, 0.2)], 12), LINEN))

# z puvodniho modelu si sama nese jen kozene rukavice, zbytek pripoji Unreal
layer = {x.index for x in body.vertex_groups if any(k in x.name for k in ("hand_", "index", "middle", "ring", "pinky", "thumb"))}
grip = {x.index for x in body.data.vertices if sum(g_.weight for g_ in x.groups if g_.group in layer) >= 0.35}
flesh = piece(body, "telo", lambda p: p.material_index == 1 and all(x.index in grip for x in p.verts))

# --- vahy: obleceni se hybe jako puvodni brneni pod nim, jen bez prevesku a stitu
ALIAS = {"butt": "pelvis", "back_fur": "spine_03", "loin": "pelvis", "tassel": "pelvis", "hip_strap03": "pelvis", "hip_strap04": "pelvis", "hip_strap": "thigh", "thigh_twist": "thigh", "calf_twist": "calf", "upperarm_twist": "upperarm", "lowerarm_twist": "lowerarm", "shield": "lowerarm", "shoulder": "clavicle", "chest": "spine_03", "fur": "spine_03", "cape": "spine_03", "cloth": "pelvis"}


def main_bone(name):
    for k, x in ALIAS.items():
        if name.startswith(k):
            return x if x in ("pelvis", "spine_03") else x + ("_l" if "_l" in name else "_r")
    return name


only(*parts)
bpy.context.view_layer.objects.active = vest
bpy.ops.object.join()
suit = bpy.context.view_layer.objects.active
suit.name = "obleceni"
b = bmesh.new()
b.from_mesh(suit.data)
bmesh.ops.triangulate(b, faces=b.faces)
b.to_mesh(suit.data)
b.free()

def weights_from(*sources):
    """Funkce, ktera k bodu vrati vahy nejblizsi plochy puvodniho modelu a vzdalenost k ni"""
    points, faces, pull = [], [], []
    for o in sources:
        names = {x.index: main_bone(x.name) for x in o.vertex_groups}
        faces += [tuple(i + len(points) for i in p.vertices) for p in o.data.polygons]
        for x in o.data.vertices:
            w = {}
            for g_ in x.groups:
                w[names[g_.group]] = w.get(names[g_.group], 0) + g_.weight
            points.append(x.co.copy())
            pull.append(w)
    near = BVHTree.FromPolygons(points, faces)

    def find(co):
        _, _, i, far = near.find_nearest(co)
        w = {}
        for j in faces[i]:
            d = 1 / ((points[j] - co).length + 0.1)
            for k, value in pull[j].items():
                w[k] = w.get(k, 0) + value * d
        t = sum(w.values()) or 1
        return {k: x / t for k, x in w.items()}, far
    return find


o = piece(body, "zdroj", lambda p: p.material_index in (0, 2, 4, 5) or p.material_index == 1 and abs(p.calc_center_median().x) > 47)
find, find_arm = weights_from(bare, o), weights_from(bare)
bpy.data.objects.remove(o)
weight = [find(x.co)[0] for x in suit.data.vertices]
links = [[] for _ in weight]
for e in suit.data.edges:
    links[e.vertices[0]].append(e.vertices[1])
    links[e.vertices[1]].append(e.vertices[0])
for _ in range(6):
    out = []
    for i, w in enumerate(weight):
        s = {k: x for k, x in w.items()}
        for j in links[i]:
            for k, x in weight[j].items():
                s[k] = s.get(k, 0) + x / len(links[i])
        t = sum(s.values())
        out.append({k: x / t for k, x in s.items()})
    weight = out
# u holych ramen se latka musi hybat presne se svalem, jinak ji kuze prorazi
for i, x in enumerate(suit.data.vertices):
    w, far = find_arm(x.co)
    k = max(0.0, min(1.0, (5.5 - far) / 3))
    if k:
        weight[i] = {n_: weight[i].get(n_, 0) * (1 - k) + w.get(n_, 0) * k for n_ in {*w, *weight[i]}}
hang = {i for p in suit.data.polygons if suit.data.materials[p.material_index] in (LEATHER, INDIGO, ROPE) for i in p.vertices if 50 < suit.data.vertices[i].co.z < 112 and abs(suit.data.vertices[i].co.x) < 32}
log("kosti", sorted({k for w in weight for k in w}))
for i, x in enumerate(suit.data.vertices):
    if x.co.z > 176:
        weight[i] = {"head": 1.0}
    elif i in hang:
        # cip zastery mezi nohama nesmi patrit jen jedne z nich
        k = max(0.0, min(1.0, 0.5 + x.co.x / 15))
        low = max(0.0, min(1.0, (107 - x.co.z) / 16)) * 0.96
        w = {"thigh_l": low * k, "thigh_r": low * (1 - k), "pelvis": 1 - low}
        weight[i] = w

# --- nastroje, kazdy pevne v jedne ruce
def tool(name, shape, place, mat, bone, segments=1):
    v, f = shape
    o = make(name, [place @ Vector(p) for p in v], f, mat)
    if name.startswith("hlava"):
        o.data.shade_flat()
    held.append((o, bone))


def bar(x0, x1, w, h, cy=0.0, cz=0.0, n=8):
    """Tyc podel osy nastroje; w, h pulky rozmeru"""
    return loft([((x0, cy, cz), h * 0.8, w * 0.8), ((x0 + 0.6, cy, cz), h, w), ((x1 - 0.6, cy, cz), h, w), ((x1, cy, cz), h * 0.8, w * 0.8)], n)


def block(cx, cy, cz, sx, sy, sz, taper=0.86):
    v = [(cx + a * sx * (taper if abs(b) > 1 else 1), cy + math.copysign(1, b) * sy * (1 if abs(b) > 1 else 0.82), cz + c * sz * (taper if abs(b) > 1 else 1)) for b in (-2, -1, 1, 2) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(3) for k in range(4)] + [(3, 2, 1, 0), (12, 13, 14, 15)]


held = []
tool("topurko", bar(-9, 29, 1.45, 1.15, n=10), HAND_R, WOOD, "hand_r")
tool("hlava_kladiva", block(26, 0.8, 0, 2.7, 6.2, 2.5), HAND_R, IRON, "hand_r")
for s in (1, -1):
    tool(f"kleste{s}", loft([((-13, s * 1.5, 0), 0.6, 0.6), ((8, s * 1.1, 0), 0.65, 0.65), ((18, 0, s * 0.3), 0.9, 1.1), ((24, -s * 2.0, 0), 0.7, 0.8), ((33, -s * 1.1, 0), 0.6, 0.6)], 8), HAND_L, IRON, "hand_l")
tool("zhave", block(38, 0, 0, 8.5, 1.1, 1.9, 0.9), HAND_L, HOT, "hand_l")
start = len(suit.data.vertices)
only(*[o for o, _ in held], suit)
counts = [(len(o.data.vertices), bone) for o, bone in held]
bpy.ops.object.join()
suit = bpy.context.view_layer.objects.active
weight = weight[:start] + [{bone: 1.0} for n_, bone in counts for _ in range(n_)]
assert len(weight) == len(suit.data.vertices)
for name in sorted({k for w in weight for k in w}):
    suit.vertex_groups.new(name=name)
index = {x.name: x for x in suit.vertex_groups}
for i, w in enumerate(weight):
    top = sorted(w.items(), key=lambda p: -p[1])[:4]
    t = sum(x for _, x in top)
    for k, x in top:
        if x / t > 0.01:
            index[k].add([i], x / t, "REPLACE")
log("obleceni", triangles(suit), "trojuhelniku")

for o in bpy.data.objects:
    o.hide_render = o is not suit
suit.data.uv_layers.new(name="UVMap")
unwrap(suit, 0.002)
bake(suit, None, 2048, shade=0.7)
suit.data.uv_layers["Atlas"].name = "UVMap"
if sys.argv[-1] != "nahled":
    suit.data.materials[0].name = "Obleceni_skin02"
    # zhave zelezo zastineni ztmavilo, musi zustat syte, aby v Unrealu svitilo
    img = bpy.data.images.load(f"{OUT}/T_kovar_D.png")
    px = np.array(img.pixels[:], "f").reshape(-1, 4)
    hot = (px[:, 0] > 0.15) & (px[:, 0] > px[:, 1] * 2.6) & (px[:, 0] > px[:, 2] * 5)
    px[hot, :3] = 1.0, 0.36, 0.08
    img.pixels = px.ravel()
    img.save()
    log("zhave zelezo", int(hot.sum()), "bodu")

# --- hlava, ruce a obleceni dohromady
# rukavice bez zkrucovacich kosti
twist = {x.index: main_bone(x.name) for x in flesh.vertex_groups if "twist" in x.name}
for p in flesh.data.vertices:
    for g_, w in [(g_.group, g_.weight) for g_ in p.groups if g_.group in twist]:
        flesh.vertex_groups[twist[g_]].add([p.index], w, "ADD")
        flesh.vertex_groups[g_].remove([p.index])
for u in list(flesh.data.uv_layers):
    if not u.active_render:
        flesh.data.uv_layers.remove(u)
flesh.data.uv_layers[0].name = "UVMap"
only(suit, flesh)
bpy.ops.object.join()
smith = bpy.context.view_layer.objects.active
smith.name = "SK_Kovar"
bpy.data.objects.remove(body)
only(smith)
bpy.ops.object.material_slot_remove_unused()
smith.parent = arm
m = smith.modifiers.new("kostra", "ARMATURE")
m.object = arm
arm.name = arm.data.name = "root"
smith.hide_render = False


def export(name, kinds, anim):
    only(*([smith] if "MESH" in kinds else []), arm)
    bpy.ops.export_scene.fbx(filepath=f"{DIR}/{name}.fbx", use_selection=True, object_types=kinds, add_leaf_bones=False, bake_anim=anim, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_simplify_factor=0.0, mesh_smooth_type="FACE", path_mode="STRIP", use_tspace=False)


export("SK_Kovar", {"ARMATURE", "MESH"}, False)
log("postava", triangles(smith), "trojuhelniku,", [s.name for s in smith.material_slots])

# --- kovani: prsty a oblicej z klidu hrdiny, zbytek tela spocitany z cilu rukou a nohou
idle, extra = bring("Idle")
scene.frame_set(1)
calm = {p.name: p.matrix_basis.to_quaternion().to_matrix().to_4x4() for p in idle.pose.bones}
for o in (idle, extra):
    if o:
        bpy.data.objects.remove(o)
order = [b.name for b in arm.data.bones]      # rodice jsou v seznamu vzdy pred detmi
parent = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
local = {k: rest[p].inverted() @ rest[k] if p else rest[k] for k, p in parent.items()}
BODY = ("pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "neck_01", "neck_02", "head")


def basis(x, z):
    """Souradnice z hlavniho smeru a priblizneho kolmeho"""
    x = x.normalized()
    z = (z - x * z.dot(x)).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def limb_pose(pose, upper, lower, end, target, pole):
    """Dve kosti od pevneho kloubu k cili, loket nebo koleno miri k pole. Vrati, o kolik ruka nedosahne."""
    a, b, c = (rest[k].translation for k in (upper, lower, end))
    start, goal = pose[upper].translation, target.translation
    l1, l2, way = (b - a).length, (c - b).length, goal - start
    far = way.length
    d = min(far, (l1 + l2) * 0.998)
    along = way.normalized()
    side = (pole - along * pole.dot(along)).normalized()
    k = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    joint = start + along * k + side * math.sqrt(max(0.0, l1 * l1 - k * k))
    tip = start + along * d
    flat0, flat1 = (b - a).cross(c - b), (joint - start).cross(tip - joint)
    for bone, p, d0, d1 in ((upper, start, b - a, joint - start), (lower, joint, c - b, tip - joint)):
        turn = basis(d1, flat1) @ basis(d0, flat0).transposed()
        pose[bone] = Matrix.Translation(p) @ (turn @ rest[bone].to_3x3()).to_4x4()
    pose[end] = Matrix.Translation(tip) @ target.to_3x3().to_4x4()
    return far - d


def body_pose(turns, hips, targets):
    """Cela postava: ohyby trupu ve stupnich (predklon, natoceni), poloha panve a cile koncetin"""
    pose, miss = {}, 0.0
    for k in order:
        if k in pose:
            continue
        m = (pose[parent[k]] if parent[k] else Matrix()) @ local[k]
        if k == "pelvis":
            m.translation = Vector(hips)
        if k in BODY:
            lean, twist = turns.get(k, (0, 0))
            c = m.translation.copy()
            m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(twist), 4, "Z") @ Matrix.Rotation(math.radians(lean), 4, "X") @ Matrix.Translation(-c) @ m
        elif "twist" not in k:
            m = m @ calm.get(k, Matrix())
        pose[k] = m
        for upper, lower, end, target, pole in targets:
            if k == upper:
                miss = max(miss, limb_pose(pose, upper, lower, end, target, pole))
    return pose, miss


FEET = []
for s, x, y, turn in (("l", 17, -9, 10), ("r", -19, 15, -22)):
    m_ = Matrix.Translation((x, y, spot("foot_" + s).z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ rest["foot_" + s].to_3x3().to_4x4()
    FEET.append(("thigh_" + s, "calf_" + s, "foot_" + s, m_, Vector((0.15 if s == "l" else -0.25, -1, 0))))

FPS, BEAT, HITS, REST = 30, 33, 3, 39
END = BEAT * HITS + REST
strike = frame((-10, ANVIL_Y + 25, ANVIL_TOP + 2.4 + 5.6), (0.36, -0.93, 0.02), (0, 0, -1))
raised = frame((-25, -27, 158), (0.12, -0.18, 0.97), (0.05, -0.97, -0.20))
hold = frame((24, ANVIL_Y + 31, ANVIL_TOP + 9), Vector((2, ANVIL_Y, ANVIL_TOP + 1.4)) - Vector((24, ANVIL_Y + 31, ANVIL_TOP + 9)), (0, 0, -1))


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lift(f):
    """Jak vysoko je kladivo: 0 = na zeleze, 1 = nad ramenem. Uder dopada vzdy na konci taktu."""
    if f >= BEAT * HITS:
        # odpocinek: kladivo se jen nadzvedne a kovar zelezo otoci
        t = (f - BEAT * HITS) / REST
        return 0.16 * ease(t * 4) * (1 - ease(t * 4 - 3))
    t = (f % BEAT) / BEAT
    up = ease(t / 0.62)
    return up * (1 - max(0.0, (t - 0.74) / 0.26) ** 2.2)


def tool_matrix(k):
    q = strike.to_quaternion().slerp(raised.to_quaternion(), ease(k) * 0.7 + k * 0.3)
    a, b_, c_ = strike.translation, Vector((-21, -48, 134)), raised.translation
    p = a * (1 - k) ** 2 + b_ * 2 * k * (1 - k) + c_ * k * k
    return Matrix.Translation(p) @ q.to_matrix().to_4x4()


scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, END
baked, miss = [], 0.0
for f in range(END + 1):
    k = lift(f % END)
    low, breath = 1 - k, math.sin(2 * math.pi * f / END)
    # kleste pri odpocinku pootoci zelezo
    turn = math.sin(math.pi * ease((f % END - BEAT * HITS) / REST)) * 50
    turns = {"pelvis": (13 + 3 * low, -4 * k), "spine_01": (7 + 3 * low, -4 * k), "spine_02": (7 + 3 * low + 0.6 * breath, -5 * k), "spine_03": (5 + 3 * low, -5 * k), "neck_01": (4, 6 * k), "head": (6, 6 * k)}
    hands = [("upperarm_r", "lowerarm_r", "hand_r", tool_matrix(k) @ HAND_R.inverted() @ rest["hand_r"], Vector((-1, 0.5, -0.55))),
             ("upperarm_l", "lowerarm_l", "hand_l", hold @ Matrix.Rotation(math.radians(turn), 4, "X") @ HAND_L.inverted() @ rest["hand_l"], Vector((1, 0.5, -0.7)))]
    pose, m_ = body_pose(turns, (0, 3 + 2 * low, 103 - 2.0 * low), FEET + hands)
    baked.append(pose)
    miss = max(miss, m_)
log("ruka nebo noha nedosahne o", round(miss, 1), "cm")

last = {}
arm.animation_data_clear()
for p in arm.pose.bones:
    p.rotation_mode = "QUATERNION"
for f, pose in enumerate(baked):
    for k in order:
        own = local[k].inverted() @ (pose[parent[k]].inverted() @ pose[k] if parent[k] else pose[k])
        loc, q, _ = own.decompose()
        if k in last and last[k].dot(q) < 0:
            q.negate()
        last[k] = q.copy()
        p = arm.pose.bones[k]
        p.location, p.rotation_quaternion = loc, q
        p.keyframe_insert("location", frame=f)
        p.keyframe_insert("rotation_quaternion", frame=f)
export("A_Kovani", {"ARMATURE"}, True)

# --- kontrola ocima: uder a naprah zepredu i zboku, s kovadlinou jako kvadrem
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, ANVIL_Y, ANVIL_TOP / 2))
bpy.context.object.scale = (52, 20, ANVIL_TOP)
world = scene.world or bpy.data.worlds.new("svet")
scene.world = world
if world.node_tree is None:
    world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.7, 0.85, 1)
sun = bpy.data.objects.new("slunce", bpy.data.lights.new("slunce", "SUN"))
sun.data.energy, sun.rotation_euler = 3.0, (0.8, 0.2, 0.4)
cam = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
for o in (sun, cam):
    scene.collection.objects.link(o)
scene.camera = cam
cam.data.clip_end, cam.data.angle = 5000, 0.6
scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 520, 760
scene.render.image_settings.file_format = "PNG"
SKIN, HAIR = nodes("kuze_nahled")[0], nodes("vlasy_nahled")[0]
for m, color in ((SKIN, (0.50, 0.29, 0.19, 1)), (HAIR, (0.05, 0.035, 0.025, 1))):
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = color
for o in (bare, face):
    for i in range(len(o.data.materials)):
        o.data.materials[i] = HAIR if o is face and i == 5 else SKIN
    o.modifiers.new("kostra", "ARMATURE").object = arm
    o.hide_render = False
whole, close = (Vector((0, -20, 105)), 400), (Vector((0, -28, 165)), 190)
for i, (f, d, (aim, far)) in enumerate(((0, (0.7, -1, 0.15), whole), (int(BEAT * 0.68), (-1, 0.9, 0.1), whole), (0, (0.1, 1, 0.25), close), (0, (0.6, -1, 0.0), close), (int(BEAT * 0.68), (-0.3, -1, -0.05), close))):
    scene.frame_set(f)
    d = Vector(d).normalized()
    cam.location = aim + d * far
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = f"{DIR}/nahled{i}.png"
    bpy.ops.render.render(write_still=True)
log("hotovo")
