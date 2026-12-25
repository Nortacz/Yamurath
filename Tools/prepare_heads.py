"""Vymodeluje hlavy vesnicanu z hlavy hrdiny podle heads.py: tvar obliceje, uces a vousy z pramenu. Kuzi kresli draw_heads.py, do hry je nahraje make_heads.py.
blender -b --factory-startup --python prepare_heads.py -- [nahled] [postava ...]
Vsechno v cm, postava kouka k -Y."""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heads import PEOPLE, hair, shape, step, turn  # noqa: E402

HOME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno")
OUT = os.path.join(HOME, "Hlavy")
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SKIN, STRANDS = "M04_Head_skin04", "Prameny_skin11"         # Unreal radi materialy podle cisla na konci
BALLS = ("M07",)                                       # oci zustavaji kulate, jen se posunou

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.scale_length = 0.01
bpy.ops.import_scene.fbx(filepath=f"{HOME}/Kovar/Greystone_Tough.fbx")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
base = next(o for o in bpy.data.objects if o.type == "MESH")


def only(*objects):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


only(base)
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
base.modifiers.clear()
only(arm)
arm.name = arm.data.name = "root"
b = bmesh.new()
b.from_mesh(base.data)
bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index < 4 or f.material_index == 5], context="FACES")
b.to_mesh(base.data)
b.free()
only(base)
bpy.ops.object.material_slot_remove_unused()
if base.data.has_custom_normals:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
base.data.shade_smooth()
slots = [m.name for m in base.data.materials]
P0 = np.empty(len(base.data.vertices) * 3, "f")
base.data.vertices.foreach_get("co", P0)
P0 = P0.reshape(-1, 3)
owner = np.zeros(len(P0), int)
for f in base.data.polygons:
    for i in f.vertices:
        owner[i] = f.material_index
# kuze ma vlastni obrazek jen s hlavou: vyrez 0.6 x 0.4 z puvodniho
layer = base.data.uv_layers[0].data
for f in base.data.polygons:
    if slots[f.material_index] == SKIN:
        for i in f.loop_indices:
            u, v = layer[i].uv
            layer[i].uv = (u / 0.6, 1 - (1 - v) / 0.4)
base.data.calc_loop_triangles()
tris = [t for t in base.data.loop_triangles if slots[t.material_index] == SKIN]
np.savez(f"{OUT}/hlava.npz", pos=P0[[list(t.vertices) for t in tris]], uv=np.array([[layer[i].uv[:] for i in t.loops] for t in tris], "f"), normal=np.array([[base.data.vertices[i].normal[:] for i in t.vertices] for t in tris], "f"))

# prameny v obrazku, leva pulka: (u0, u1, koren, konec), prava pulka je hladky uces
LONG, WILD, THIN, TUFT, SHORT = (0.05, 0.15, 0.40, 0.0), (0.228, 0.355, 0.415, 0.065), (0.53, 0.69, 0.97, 0.73), (0.045, 0.145, 0.80, 0.645), (0.36, 0.46, 0.975, 0.795)


class Hairs:
    """Sbira prameny a plochy vlasu do jedne site"""

    def __init__(self, seed):
        self.v, self.f, self.uv, self.bone = [], [], [], []
        self.rnd = np.random.default_rng(seed)

    def patch(self, rows, uvs, bone):
        """rows[j][i] = bod, uvs stejne; plocha mezi radky"""
        n, start = len(rows[0]), len(self.v)
        for r in rows:
            self.v += [Vector(p) for p in r]
        self.bone += [bone] * (n * len(rows))
        for j in range(len(rows) - 1):
            for i in range(n - 1):
                self.f.append([start + j * n + i, start + j * n + i + 1, start + (j + 1) * n + i + 1, start + (j + 1) * n + i])
                self.uv.append([uvs[j][i], uvs[j][i + 1], uvs[j + 1][i + 1], uvs[j + 1][i]])

    def card(self, p, n, d, length, width, look, bone="head", drop=0.0, seg=4, keep=None, taper=0.35):
        """Pramen od korene p smerem d, drop ho postupne ohne dolu, keep(bod) ho drzi nad kuzi"""
        p, n, d = Vector(p), Vector(n).normalized(), Vector(d).normalized()
        u0, u1, root, tip = look
        if self.rnd.random() < 0.5:
            u0, u1 = u1, u0
        rows, uvs = [], []
        for k in range(seg + 1):
            t = k / seg
            side = d.cross(n)
            side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
            up = side.cross(d).normalized()
            w = width * (1 - taper * t) / 2
            rows.append([p - side * w, p + up * w * 0.35, p + side * w])
            uvs.append([(u * 0.5, 1 - (root + (tip - root) * t)) for u in (u0, (u0 + u1) / 2, u1)])
            d = (d + Vector((0, 0, -1)) * drop / seg).normalized()
            p = p + d * (length / seg)
            if keep:
                p = keep(p)
            n = up
        self.patch(rows, uvs, bone)

    def tube(self, rings, bone="head", n=14, turns=0.25):
        """Svazek vlasu: [(stred, sirka, vyska)], vlakna jdou podel"""
        rows, uvs, along = [], [], 0.0
        for i, (c, rx, ry) in enumerate(rings):
            c = Vector(c)
            d = (Vector(rings[min(i + 1, len(rings) - 1)][0]) - Vector(rings[max(i - 1, 0)][0])).normalized()
            side = Vector((1, 0, 0))
            deep = d.cross(side).normalized()
            along += (c - Vector(rings[max(i - 1, 0)][0])).length
            rows.append([c + side * rx * math.cos(k * 2 * math.pi / n) + deep * ry * math.sin(k * 2 * math.pi / n) for k in range(n + 1)])
            uvs.append([(0.5 + 0.5 * turns * k / n, along / 30) for k in range(n + 1)])
        self.patch(rows, uvs, bone)

    def build(self, name):
        m = bpy.data.meshes.new(name)
        m.from_pydata([v[:] for v in self.v], [], self.f)
        o = bpy.data.objects.new(name, m)
        scene.collection.objects.link(o)
        m.materials.append(bpy.data.materials.get(STRANDS) or bpy.data.materials.new(STRANDS))
        for name_ in [u.name for u in base.data.uv_layers]:
            data = m.uv_layers.new(name=name_).data
            for f, quad in zip(m.polygons, self.uv):
                for i, u in zip(f.loop_indices, quad):
                    data[i].uv = u
        for i, bone in enumerate(self.bone):
            (o.vertex_groups.get(bone) or o.vertex_groups.new(name=bone)).add([i], 1.0, "REPLACE")
        m.shade_smooth()
        return o


def scalp(h, who, mesh, knot):
    """Uces: kuze pod vlasy zvednuta nad hlavu, vlakna bezi k uzlu"""
    thick = {"dozadu": 0.85, "celo": 0.8, "strany": 0.55}[PEOPLE[who]["style"]]
    b = bmesh.new()
    b.from_mesh(mesh)
    at = b.verts.layers.float_vector.new("puvodni")
    for v, p in zip(b.verts, P0):
        v[at] = Vector(p.tolist())
    inside = hair(P0, who)
    b.verts.ensure_lookup_table()
    keep = [f for f in b.faces if slots[f.material_index] == SKIN and max(inside[v.index] for v in f.verts) > -0.4]
    bmesh.ops.delete(b, geom=[f for f in b.faces if f not in set(keep)], context="FACES")
    bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=1, use_grid_fill=True, smooth=0.6)
    bmesh.ops.triangulate(b, faces=b.faces[:])
    b.normal_update()
    b.verts.ensure_lookup_table()
    s = hair(np.array([v[at][:] for v in b.verts]), who)
    axis = (Vector((0, 0.5, 190)) - knot).normalized()
    e1 = Vector((1, 0, 0))
    e2 = axis.cross(e1).normalized()
    ang, far, spot = [], [], []
    for v, k in zip(b.verts, s):
        d = v.co - knot
        ang.append(math.atan2(d.dot(e2), d.dot(e1)) / (2 * math.pi) + 0.5)
        far.append(d.length)
        wave = 0.12 * math.sin(ang[-1] * 2 * math.pi * 23) + 0.09 * math.sin(ang[-1] * 2 * math.pi * 41 + 1.7)
        spot.append(v.co + v.normal * (-0.12 + (thick + wave) * float(step(-0.15, 2.6, np.float32(k)))))
    start = len(h.v)
    h.v += spot
    h.bone += ["head"] * len(spot)
    for f in b.faces:
        a = [ang[v.index] for v in f.verts]
        if max(a) - min(a) > 0.5:
            a = [x + (x < 0.5) for x in a]
        h.f.append([start + v.index for v in f.verts])
        h.uv.append([(0.5 + 0.5 * x, 1 - far[v.index] / 34) for x, v in zip(a, f.verts)])
    b.free()


def breast(b, tree):
    """Kuze pod krkem do vystrihu kimona. Obrazek si bere zrcadlove z krku nad ni."""
    b.faces.ensure_lookup_table()
    layer_ = b.loops.layers.uv[0]
    v, uv, weight = [], [], []
    turns, drops = np.arange(-84, 85, 6), (0, 0.8, 1.8, 3.0, 4.4, 6.0, 7.8, 10.0)
    for d in drops:
        for t in turns:
            a = math.radians(t)
            way, top = Vector((math.sin(a), -math.cos(a), 0)), float(np.interp(abs(t), (0, 30, 60, 90), (168.2, 168.9, 169.8, 172.4)))

            def hit(z):
                p, _, i, _ = tree.ray_cast(Vector((0, 1.3, z)) + way * 30, -way)
                corner = b.faces[i].loops[:3]
                return p, barycentric_transform(p, *(c.vert.co for c in corner), *(Vector((*c[layer_].uv, 0)) for c in corner))

            p0, _ = hit(top)
            p = p0 - way * 0.06 + (way * (0.35 * d + 0.03 * d * d) if d else Vector())
            p.z = top - d
            v.append(p)
            uv.append(hit(min(top + 0.1 + d * 0.75, 176.0))[1][:2])
            weight.append(float(step(160, 169, np.float32(p.z))))
    n = len(turns)
    m = bpy.data.meshes.new("vystrih")
    m.from_pydata([p[:] for p in v], [], [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(drops) - 1) for i in range(n - 1)])
    o = bpy.data.objects.new("vystrih", m)
    scene.collection.objects.link(o)
    m.materials.append(bpy.data.materials[SKIN])
    for u in base.data.uv_layers:
        data = m.uv_layers.new(name=u.name).data
        for loop in m.loops:
            data[loop.index].uv = uv[loop.vertex_index]
    for name, flip in (("neck_01", False), ("spine_03", True)):
        g = o.vertex_groups.new(name=name)
        for i, k in enumerate(weight):
            g.add([i], 1 - k if flip else k, "REPLACE")
    m.shade_smooth()
    return o


def people(who):
    look = PEOPLE[who]
    o = base.copy()
    o.data = base.data.copy()
    o.name = "SK_Hlava_" + who
    scene.collection.objects.link(o)
    q = shape(P0.astype("d"), who)
    for ball in [k for k, n in enumerate(slots) if n.startswith(BALLS)]:
        for side in (1, -1):
            pick = (owner == ball) & (np.sign(P0[:, 0]) == side)
            center = np.array([[3.4 * side, -9.4, 191.1]])
            q[pick] = P0[pick] + (shape(center, who) - center)
    o.data.vertices.foreach_set("co", q.astype("f").ravel())
    o.data.update()
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if slots[f.material_index] != SKIN], context="FACES")
    tree = BVHTree.FromBMesh(b)
    chest = [breast(b, tree)] if look["neck"] < 0.9 else []
    b.free()

    def root(angle, z, lift=0.0, yc=0.5):
        """Bod na kuzi podle uhlu kolem hlavy a vysky"""
        a = math.radians(angle)
        d = Vector((math.sin(a), -math.cos(a), 0))
        hit, n, *_ = tree.ray_cast(Vector((0, yc, z)) + d * 30, -d)
        return hit + n * lift, n

    def above(gap):
        def keep(p):
            hit, n, _, far = tree.find_nearest(p)
            return p if (p - hit).dot(n) > gap else hit + n * gap
        return keep

    h = Hairs(sum(map(ord, who)))
    R = h.rnd
    if look["style"] != "holy":
        knot = Vector(look["uzel"])
        scalp(h, who, o.data, knot)
        if look["style"] != "strany":
            # jemny prechod na cele a spancich
            from heads import LINE
            for a in np.arange(-150, 150, 3.4):
                z = np.interp(abs(a), LINE[:, 0], LINE[:, 1]) + look["ustup"] * float(step(60, 20, np.float32(abs(a))))
                if look["style"] == "celo" and abs(a) < 40 or 68 < abs(a) < 108:
                    continue
                p, n = root(a + R.uniform(-1, 1), min(z + R.uniform(-0.25, 0.25), 200.6), 0.02)
                h.card(p, n, (knot - p).normalized() * 0.9 + n * 0.12, R.uniform(3.0, 4.6), 1.5, SHORT, keep=above(0.25), seg=3)
                # delsi pramen pres uces, aby nevypadal jako prilba
                for lift in (1.5, 4.0):
                    p, n = root(a + R.uniform(-3, 3), min(z + lift, 201.6), 0.3)
                    if hair(np.array([p[:]]), who)[0] > 0.8:
                        h.card(p, n, knot - p, min((knot - p).length * 0.95, R.uniform(8, 12)), R.uniform(1.6, 2.4), LONG, keep=above(R.uniform(0.85, 1.05)), seg=5, taper=0.6)
        if look["knot"] == "drdol":
            h.tube([((0, 5.6, 200.6), 1.5, 1.5), ((0, 6.6, 201.5), 1.1, 1.1), ((0, 6.9, 202.1), 1.8, 1.7), ((0, 7.2, 203.0), 2.2, 2.0), ((0, 7.4, 204.0), 1.9, 1.7), ((0, 7.6, 204.8), 1.1, 1.0), ((0, 7.6, 205.0), 0.1, 0.1)])
        if look["knot"] == "conmage":
            h.tube([((0, 6.0, 199.4), 2.2, 2.2), ((0, 7.2, 200.9), 1.35, 1.35), ((0, 7.5, 202.0), 1.3, 1.2), ((0, 6.0, 202.8), 1.75, 1.2), ((0, 3.2, 203.5), 1.85, 1.2), ((0, -0.2, 203.6), 1.75, 1.05), ((0, -2.6, 203.2), 1.9, 0.85), ((0, -2.7, 203.2), 0.1, 0.1)])
        if look["knot"] == "stetka":
            h.tube([((0, 5.6, 200.2), 1.5, 1.5), ((0, 6.9, 201.9), 0.85, 0.85), ((0, 7.3, 202.8), 0.9, 0.9)])
            for k in range(14):
                a = k * 2.4
                h.card((0.45 * math.cos(a), 7.2 + 0.45 * math.sin(a), 202.4), (math.cos(a), math.sin(a), 0.2), (0.45 * math.cos(a), 0.35 + 0.45 * math.sin(a), 1), R.uniform(3.5, 5), 1.5, TUFT, drop=0.5)
        if look["knot"] == "ohon":
            h.tube([((0, 9.4, 193.4), 1.6, 1.6), ((0, 11.3, 192.6), 0.9, 0.9), ((0, 12.6, 191.0), 1.2, 1.0), ((0, 13.4, 188), 1.2, 0.9), ((0, 13.6, 184), 0.8, 0.5), ((0, 13.5, 180), 0.2, 0.2)])
            for k in range(22):
                a = k * 2.4
                h.card((0.7 * math.cos(a), 12.6 + 0.5 * math.sin(a), 190.6), (math.cos(a) * 0.8, 0.4 + math.sin(a), 0.1), (0.16 * math.cos(a), 0.3 + 0.12 * math.sin(a), -1), R.uniform(12, 19), 2.0, LONG if k % 3 else WILD, drop=0.6, seg=5)
            for s in (1, -1):       # volne prameny u spanku
                for k in range(3):
                    p, n = root(s * (50 + 5 * k), 195.4 - k, 0.2)
                    h.card(p, n, (0.15 * s, -0.2, -1), R.uniform(8, 11), 0.9, THIN, drop=0.5, seg=5, keep=above(0.25))
    if who == "Poustevnik":         # dlouhe vlasy po stranach a vzadu
        for a in np.arange(72, 288, 4.2):
            side = a if a <= 180 else a - 360
            for z in (195.6, 192.2, 188.6):
                if z < np.interp(abs(side), (72, 105, 118, 180), (194, 192, 187, 186)):
                    continue
                p, n = root(side + R.uniform(-2, 2), z + R.uniform(-0.6, 0.6), 0.25)
                h.card(p, n, n * 0.35 + Vector((0, 0.1, -1)), R.uniform(14, 19) - (195.6 - z) * 0.7, 2.3, LONG if R.random() < 0.7 else WILD, drop=0.7, seg=5, keep=above(0.5))

    def beard(rows, spread, longest, shortest, width, drop, jaw="C_jaw", out=0.5, looks=(LONG, WILD)):
        """rows = [(vyska korenu, podil delky)], prameny visi z brady a celisti"""
        for z, part in rows:
            wide = spread * (1 if z < 181.5 else 0.8)
            count = max(3, int(wide * 2 * 0.34 / width))
            for a in np.linspace(-wide, wide, count):
                a += R.uniform(-1.5, 1.5)
                p, n = root(a, z + abs(a) * 0.03 + R.uniform(-0.2, 0.2), 0.0, -3.0)
                long = (shortest + (longest - shortest) * (1 - min(1, abs(a) / spread) ** 1.4)) * part * R.uniform(0.85, 1.12)
                h.card(p - n * 0.1, n, n * out + Vector((0, 0, -0.75)), long, width * R.uniform(0.85, 1.15), looks[int(R.random() > 0.65)], jaw, drop, 5 if long > 6 else 3)

    def moustache(length, width, drop, reach=2.9, look_=LONG, out=0.35):
        for s in (1, -1):
            for x in np.arange(0.25, reach, 0.34):
                hit, n, *_ = tree.ray_cast(Vector((s * x, -40, 185.55 - x * 0.16 + R.uniform(-0.08, 0.08))), Vector((0, 1, 0)))
                k = x / reach
                h.card(hit - n * 0.06, n, n * out + Vector((s * (0.55 + 0.5 * k), 0, -0.55 - 0.2 * k)), length * (0.45 + 0.55 * k) * R.uniform(0.85, 1.1), width, look_, "head", drop, 4)

    def brows(length, width, drop, look_=SHORT):
        for s in (1, -1):
            for k in np.linspace(0, 1, 9):
                x = 1.6 + 3.3 * k
                hit, n, *_ = tree.ray_cast(Vector((s * x, -40, 193.05 + 0.5 * math.sin(k * 2.6) - 0.35 * k)), Vector((0, 1, 0)))
                h.card(hit - n * 0.04, n, n * 0.4 + Vector((s * 0.9, 0, 0.25 - 0.7 * k)), length * (0.6 + 0.5 * k) * R.uniform(0.85, 1.15), width, look_, "head", drop, 3)

    if who == "Starosta":
        beard([(178.9, 1.0), (179.5, 1.0), (180.1, 0.9), (180.8, 0.8), (181.5, 0.65)], 27, 13, 7, 1.6, 0.9)
        moustache(5.0, 0.8, 0.9)
        brows(1.6, 0.75, 0.5)
    if who == "Poustevnik":
        beard([(178.8, 1.0), (179.5, 1.0), (180.2, 0.95), (180.9, 0.85), (181.6, 0.7), (182.2, 0.5)], 48, 26, 11, 2.0, 0.9)
        moustache(12.0, 0.95, 1.1)
        brows(3.4, 0.8, 1.3, TUFT)
    if who == "Kovar":
        beard([(178.8, 1.0), (179.5, 1.0), (180.3, 0.9), (181.1, 0.8), (182.0, 0.7), (182.6, 0.5)], 74, 4.2, 2.4, 1.35, 0.8, out=0.45, looks=(SHORT, TUFT))
        moustache(2.6, 0.8, 0.8, 3.1, SHORT)
        brows(1.1, 0.75, 0.2)
    if who == "General":
        beard([(178.9, 1.0), (179.5, 1.0), (180.1, 0.9), (180.8, 0.75), (181.4, 0.6)], 26, 4.6, 2.6, 1.0, 0.8, out=0.4, looks=(LONG, SHORT))
        moustache(3.0, 0.6, 0.75, 2.9)
    if who == "Kupec":
        beard([(179.3, 1.0), (179.8, 0.95), (180.3, 0.8), (180.8, 0.6)], 12, 4.4, 3.0, 0.7, 0.8, looks=(LONG, LONG))
        moustache(3.6, 0.45, 0.7, 2.6)
    if who == "Rybar":
        beard([(179.3, 1.0), (180.1, 0.8)], 16, 2.6, 1.6, 1.0, 0.7, out=0.7, looks=(TUFT, SHORT))

    objects = [o, *chest]
    if h.f:
        objects.append(h.build("vlasy_" + who))
    only(*objects)
    if len(objects) > 1:
        bpy.ops.object.join()
    o.parent = arm
    o.modifiers.clear()
    o.modifiers.new("kostra", "ARMATURE").object = arm
    only(o, arm)
    bpy.ops.export_scene.fbx(filepath=f"{OUT}/{o.name}.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", path_mode="STRIP", use_tspace=False)
    o.data.calc_loop_triangles()
    hairs = sum(o.data.materials[t.material_index].name == STRANDS for t in o.data.loop_triangles)
    print("MAKE", o.name, len(o.data.loop_triangles), "trojuhelniku, z toho vlasy", hairs, [m.name for m in o.data.materials], flush=True)
    return o


wanted = [a for a in args if a in PEOPLE] or list(PEOPLE)
made = {who: people(who) for who in wanted}

# --- nahled jen na procesoru
if "nahled" in args:
    strands = f"{OUT}/T_prameny.png"

    def look(name, color=None, image=None, alpha=False, rough=0.5, tint=None, relief=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        t, s = m.node_tree, m.node_tree.nodes["Principled BSDF"]
        s.inputs["Roughness"].default_value = rough
        if color:
            s.inputs["Base Color"].default_value = (*color, 1)
        if image and os.path.exists(image):
            i = t.nodes.new("ShaderNodeTexImage")
            i.image = bpy.data.images.load(image, check_existing=True)
            if tint:
                i.image.colorspace_settings.name = "Non-Color"
                sep, mix = t.nodes.new("ShaderNodeSeparateColor"), t.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                t.links.new(i.outputs[0], sep.inputs[0])
                t.links.new(sep.outputs[0], mix.inputs[0])
                mix.inputs[6].default_value, mix.inputs[7].default_value = ((*[(c / 255) ** 2.2 for c in x], 1) for x in tint)
                t.links.new(mix.outputs[2], s.inputs["Base Color"])
            else:
                t.links.new(i.outputs[0], s.inputs["Base Color"])
            if alpha:
                t.links.new(i.outputs[1], s.inputs["Alpha"])
        if relief and os.path.exists(relief):
            i, flip, bump = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeRGBCurve"), t.nodes.new("ShaderNodeNormalMap")
            i.image = bpy.data.images.load(relief, check_existing=True)
            i.image.colorspace_settings.name = "Non-Color"
            flip.mapping.curves[1].points[0].location, flip.mapping.curves[1].points[1].location = (0, 1), (1, 0)
            t.links.new(i.outputs[0], flip.inputs["Color"])
            t.links.new(flip.outputs[0], bump.inputs["Color"])
            bump.uv_map = base.data.uv_layers[0].name
            t.links.new(bump.outputs[0], s.inputs["Normal"])
        return m

    shared = {"M06": look("rasy", (0.02, 0.02, 0.02)), "M07": look("oko", (0.75, 0.72, 0.7), rough=0.1), "M10": look("zuby", (0.7, 0.6, 0.5))}
    clear = look("nic")
    clear.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0
    sun = bpy.data.objects.new("slunce", bpy.data.lights.new("slunce", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3.4, 0.2, (0.95, 0.1, 0.75)
    cam = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
    for o in (sun, cam):
        scene.collection.objects.link(o)
    scene.camera, cam.data.lens, cam.data.clip_end = cam, 85, 5000
    scene.world = bpy.data.worlds.new("svet")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.46, 0.55, 1)
    scene.view_settings.view_transform = "Standard"
    scene.render.engine, scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", "CPU", 14, False
    scene.cycles.transparent_max_bounces = 24
    scene.render.threads_mode, scene.render.threads = "FIXED", 6
    scene.render.resolution_x, scene.render.resolution_y = 480, 600
    base.hide_render = True
    for who, o in made.items():
        o.modifiers.clear()
        for k, m in enumerate(o.data.materials):
            if m.name == SKIN:
                o.data.materials[k] = look("kuze_" + who, (0.6, 0.4, 0.3), f"{OUT}/T_hlava_{who}_D.png", rough=0.55, relief=f"{OUT}/T_hlava_{who}_N.png")
            elif m.name == STRANDS:
                o.data.materials[k] = look("vlasy_" + who, None, strands, True, 0.45, PEOPLE[who]["hair"])
            else:
                o.data.materials[k] = shared.get(m.name[:3], clear)
    for who, o in made.items():
        for other in made.values():
            other.hide_render = other is not o
        for k, yaw in enumerate((-0.45, 1.25)):
            cam.location = (math.sin(yaw) * 100, -math.cos(yaw) * 100 - 2, 190)
            cam.rotation_euler = (Vector((0, -2, 187.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = f"{OUT}/nahled_{who}{k}.png"
            bpy.ops.render.render(write_still=True)
