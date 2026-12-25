"""Usije vesnicanum kimono, slameny klobouk, hul a prut na kostru hrdiny. Hlavy s vlasy a vousy dela prepare_heads.py, latky kresli draw_robes.py.
Predlohy vyveze make_smith.py, rukavice bere z hotoveho SK_Kovar.fbx, vysledek nahraje make_villagers.py.
blender -b --factory-startup --python prepare_villagers.py -- vse | nahled [postava]
Vsechno je v centimetrech, postava kouka k -Y, chodidla v nule."""
import math
import os
import re
import sys

SMITH = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "prepare_smith.py"), encoding="utf-8").read()
exec(SMITH.split("# --- latky a kuze")[0])                        # kostra, uchop v ruce a pomocne funkce
exec(SMITH[SMITH.index("def make("):SMITH.index("def fuse(")])
TOP = 176.0                                                        # vyska, kterou pokryva obrazek latky


def lerp(table, z):
    for (z0, *a), (z1, *b) in zip(table, table[1:]):
        if z0 <= z <= z1:
            k = (z - z0) / (z1 - z0)
            return [p + (q - p) * k for p, q in zip(a, b)]
    return table[0][1:] if z < table[0][0] else table[-1][1:]


def step(lo, hi, x):
    k = max(0.0, min(1.0, (x - lo) / (hi - lo)))
    return k * k * (3 - 2 * k)


# vyska: polomer do stran, polomer do hloubky, stred Y
BODY = [(3, 32, 25, 0), (25, 30, 23, 0), (50, 27.5, 21, -0.4), (75, 25, 18.6, -0.8), (92, 23, 16.6, -1.2), (103, 21, 14.8, -1.6), (104, 22.2, 16, -1.7), (121, 21.4, 15.4, -2.4), (122, 20.2, 14.2, -2.4), (131, 21, 14.6, -2.4),
        (141, 22, 14.6, -2.0), (150, 22.8, 13.2, -1.2), (156, 23, 11.8, -0.4), (160, 22.6, 10.6, 0.2), (163, 21, 9.8, 0.6), (165.5, 18, 9.1, 0.9), (168, 13.8, 8.5, 1.1), (170.5, 10, 8.0, 1.3), (173, 8.2, 7.6, 1.4), (178, 7.9, 7.4, 1.6)]
COLS = 96
TOP_RING = 173.0
rows = [3, 8, 14, 20, 27, 34, 42, 50, 58, 66, 75, 84, 92, 98, 102.9, 104.1, 109, 115, 120.9, 122.1, 127, 132, 137, 142, 146, 149.5, 152, 154, 156, 157.5, 159, 160.5, 162, 163.5, 165, 166.5, 168, 169.5, 171, 172, 173]
# prekladany limec: uhel od predku (kladny k leve ruce), vyska na povrchu. Leva pulka jde pres pravou.
OUTER = [(180, 174.4), (150, 174.4), (120, 174.2), (90, 174), (68, 173.4), (50, 171.6), (36, 168.6), (23, 164.6), (11, 160.4), (0, 156.6), (-12, 150.6), (-22, 142.5), (-30, 132), (-36, 120)]
INNER = [(-a, z) for a, z in OUTER[:10]] + [(5, 154.5)]


def neckline(deg):
    """Vyska vystrihu pro uhel od predku"""
    pairs = [(abs(a), z) for a, z in OUTER[:10]][::-1]
    return lerp([(a, z) for a, z in pairs], abs(deg))[0]


def surface(deg, z, lift=0.0):
    """Bod na povrchu kimona, u krku vpredu klesa a vzadu stoupa"""
    rx, ry, cy = lerp(BODY, min(z, 178))
    a = math.radians(deg - 90)
    c = math.cos(math.radians(deg))
    z2 = z - (4.6 * max(0.0, c) ** 1.5 - 2.4 * max(0.0, -c)) * step(158, 173, z)
    return Vector(((rx + lift) * math.cos(a), cy + (ry + lift) * math.sin(a), z2))


verts, faces, uv, weight = [], [], [], []


SPINE = [(100, "pelvis"), (115, "spine_01"), (128, "spine_02"), (143, "spine_03")]


def body_weight(x, z):
    """Trup po obratlech, sukne se deli mezi nohy tak zvolna, aby se mezi nimi nepretrhla"""
    if z > 143:
        k = step(24, 12, abs(x)) if z > 150 else 1.0
        neck = step(164, 172, z)
        side = "_l" if x > 0 else "_r"
        return {"spine_03": k * (1 - neck), "neck_01": k * neck, "upperarm" + side: (1 - k) * 0.5, "clavicle" + side: (1 - k) * 0.5}
    if z >= 100:
        for (z0, a), (z1, b) in zip(SPINE, SPINE[1:]):
            if z <= z1:
                k = step(z0, z1, z)
                return {a: 1 - k, b: k}
    side = step(-26, 26, x)
    low, calf = step(106, 84, z), step(72, 45, z) * 0.85
    w = {"pelvis": 1 - low}
    for s, k in (("_l", side), ("_r", 1 - side)):
        w["thigh" + s] = low * k * (1 - calf)
        w["calf" + s] = low * k * calf
    return w


def grid(count, cols, point, tex, pull):
    """Plocha count x cols bodu uzavrena dokola, svislice ve svu je dvakrat kvuli obrazku"""
    start = len(verts)
    for j in range(count):
        for i in range(cols + 1):
            p = point(j, i / cols)
            verts.append(p)
            uv.append(tex(j, i / cols))
            weight.append(pull(p, j))
    for j in range(count - 1):
        for i in range(cols):
            a = start + j * (cols + 1) + i
            faces.append((a, a + 1, a + cols + 2, a + cols + 1))


def around(j, t):
    z = rows[j]
    rx, ry, cy = lerp(BODY, z)
    a = -math.pi * 1.5 + t * 2 * math.pi                             # sev je vzadu, t = 0.5 je vpredu
    if z > 140:
        return surface(math.degrees(a) + 90, z)
    fold = step(100, 20, z) * 0.062 * (0.55 * math.sin(7 * a + 1.3) + 0.45 * math.sin(13 * a + 0.4)) + step(150, 126, z) * step(120, 126, z) * 0.02 * math.sin(9 * a)
    return Vector((rx * (1 + fold) * math.cos(a), cy + ry * (1 + fold) * math.sin(a), z))


grid(len(rows), COLS, around, lambda j, t: (0.7185 * t, rows[j] / TOP), lambda p, j: body_weight(p.x, p.z))
# ve vystrihu latka neni, je tam videt kuze krku a hrudi (prepare_heads.py)
centers = [math.degrees(math.atan2(sum(verts[i].x for i in f), -sum(verts[i].y - 1 for i in f))) for f in faces]
faces = [f for k, (f, d) in enumerate(zip(faces, centers)) if rows[k // COLS] < 150 or rows[k // COLS] + 0.7 < neckline(d) + 1.2]


def band(path, wide, high, shift, tex, count=60):
    """Pas latky podel cary na povrchu; shift ho posune dovnitr vystrihu"""
    line = []
    for k in range(count + 1):
        q = k / count * (len(path) - 1)
        i = min(int(q), len(path) - 2)
        a, b, c, d = (path[min(max(i + o, 0), len(path) - 1)] for o in (-1, 0, 1, 2))
        f = q - i
        line.append([0.5 * (2 * b[n] + (c[n] - a[n]) * f + (2 * a[n] - 5 * b[n] + 4 * c[n] - d[n]) * f * f + (3 * b[n] - a[n] - 3 * c[n] + d[n]) * f ** 3) for n in (0, 1)])
    mid = [surface(a, z, high) for a, z in line]
    out_ = []
    for a, z in line:
        n = (surface(a + 2, z) - surface(a - 2, z)).cross(surface(a, z + 1) - surface(a, z - 1)).normalized()
        flat = (surface(a, z, 3) - surface(a, z)).normalized()
        n = n if n.dot(flat) > 0 else -n
        # kolem krku limec stoji, na hrudi lezi
        out_.append(n.lerp(flat, step(168.5, 173, z)).normalized())
    out_ = [sum(out_[max(0, k - 5):k + 6], Vector()).normalized() for k in range(len(out_))]
    rings, turned = [], 1
    for k, (p, n) in enumerate(zip(mid, out_)):
        along = (mid[min(k + 1, count)] - mid[max(k - 1, 0)]).normalized()
        n = (n - along * n.dot(along)).normalized()
        across = along.cross(n)                      # u krku nahoru, na hrudi k vystrihu; strana se podel cary nemeni
        turned = turned if k else (1 if across.z > 0 else -1)
        across = across * turned
        w = wide / 2
        # konec pasu se zanori pod latku
        p = p + across * shift - n * 0.45 * max(0, k - count + 8)
        rings.append([p + across * x + n * y for x, y in ((-w, -0.9), (-w, 0.0), (-w + 0.35, 0.32), (0, 0.45), (w - 0.35, 0.32), (w, 0.0), (w - 0.1, -0.9))])
    start = len(verts)
    for k, ring in enumerate(rings):
        for i, p in enumerate(ring):
            verts.append(p)
            uv.append((tex[0] + (tex[1] - tex[0]) * i / 6, tex[2] + (tex[3] - tex[2]) * k / count))
            weight.append(body_weight(p.x, min(p.z, 169)))
    n = len(rings[0])
    faces.extend((start + k * n + i, start + k * n + i + 1, start + (k + 1) * n + i + 1, start + (k + 1) * n + i) for k in range(count) for i in range(n - 1))


# limec a lem maji v obrazku vlastni pruhy mezi trupem a rukavy (draw_robes.py)
band(INNER, 4.6, 0.35, 1.7, (0.7235, 0.728, 0.02, 0.98))
band(OUTER[:10] + [(-6, 153.6)], 4.6, 0.55, 1.7, (0.7235, 0.728, 0.02, 0.98))
band(INNER, 5.4, 0.75, 0, (0.732, 0.738, 0.02, 0.98))
band(OUTER, 5.4, 1.15, 0, (0.732, 0.738, 0.02, 0.98))

# siroke rukavy: u zapesti visi dolu
for side in (1, -1):
    mirror_x = lambda p: Vector((side * p.x, p.y, p.z))
    a, b, c = (spot(n) for n in ("upperarm_l", "lowerarm_l", "hand_l"))
    # rameno jde vodorovne dovnitr trupu, aby mezi rukavem a krkem nebyl zarez
    line = [(a + Vector((-14, 0, -5)), 1.0, 1.0), (a + Vector((-11, 0, -4.5)), 4.4, 3.6), (a + Vector((-6, 0, -3.6)), 7.0, 5.8), (a + Vector((-1, 0, -2.4)), 8.0, 7.0), (a.lerp(b, 0.12), 8.4, 7.6), (a.lerp(b, 0.35), 8.6, 9.0), (a.lerp(b, 0.7), 9.0, 11.0), (b, 9.6, 13.6), (b.lerp(c, 0.3), 9.8, 17.0), (b.lerp(c, 0.6), 10.2, 20.5), (b.lerp(c, 0.88), 10.4, 23.0), (b.lerp(c, 0.87), 9.2, 21.5), (b.lerp(c, 0.45), 7.0, 12.0)]
    bone = "_l" if side > 0 else "_r"

    def sleeve(j, t):
        center, wide, tall = line[j]
        d = (line[min(j + 1, 10)][0] - line[max(min(j, 10) - 1, 0)][0]).normalized()
        out_ = Vector((0, 1, 0)) - d * d.y
        out_.normalize()
        down = d.cross(out_)
        down = down if down.z < 0 else -down
        ang = 2 * math.pi * t
        drop = tall * (math.sin(ang) if math.sin(ang) > 0 else math.sin(ang) * min(1.0, 11.0 / tall))
        ripple = 1 + 0.05 * math.sin(5 * ang + j) * step(6, 10, min(j, 10))
        return mirror_x(center + out_ * wide * math.cos(ang) * ripple + down * drop * ripple)

    def pull(p, j):
        k = (0.1, 0.2, 0.45, 0.75, 0.92, 1, 1, 1, 1, 1, 1, 1, 1)[j]
        low = (0, 0, 0, 0, 0, 0, 0.12, 0.5, 0.88, 1, 1, 1, 1)[j]
        return {"clavicle" + bone: (1 - k) * 0.5, "spine_03": (1 - k) * 0.5, "upperarm" + bone: k * (1 - low), "lowerarm" + bone: k * low}

    grid(len(line), 40, sleeve, lambda j, t: (0.745 + 0.245 * t, 0.98 - 0.86 * min(j, 10) / 10 - 0.02 * max(0, j - 10)), pull)


def dress(name, v, f, tex, w, slot):
    o = make(name, v, f, bpy.data.materials.new(slot))
    layer = o.data.uv_layers.new(name="UVMap")
    for loop in o.data.loops:
        layer.data[loop.index].uv = tex[loop.vertex_index]
    for i, pulls in enumerate(w):
        t = sum(pulls.values())
        for bone, k in pulls.items():
            if k / t > 0.004:
                (o.vertex_groups.get(bone) or o.vertex_groups.new(name=bone)).add([i], k / t, "REPLACE")
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()
    return o


def finish(name, *parts):
    only(*parts)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.parent = arm
    o.modifiers.clear()
    m = o.modifiers.new("kostra", "ARMATURE")
    m.object = arm
    only(o, arm)
    bpy.ops.export_scene.fbx(filepath=f"{DIR}/{name}.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", path_mode="STRIP", use_tspace=False)
    log(name, triangles(o), "trojuhelniku,", [s.name for s in o.material_slots])
    return o


bpy.data.objects.remove(body)
bpy.data.objects.remove(guide)
arm.name = arm.data.name = "root"
robe = dress("roucho", verts, faces, uv, weight, "Roucho_skin02")

# rukavice kovare
other_arm, gloves = bring("SK_Kovar")
only(gloves)
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.data.objects.remove(other_arm)
b = bmesh.new()
b.from_mesh(gloves.data)
keep = next(i for i, m in enumerate(gloves.data.materials) if m.name.startswith("M01"))
bmesh.ops.delete(b, geom=[p for p in b.faces if p.material_index != keep], context="FACES")
b.to_mesh(gloves.data)
b.free()
only(gloves)
bpy.ops.object.material_slot_remove_unused()
made = [finish("SK_Roucho", robe, gloves)]


def lone(name, shapes, bone, slot, tex):
    """Predmet pevne na jedne kosti"""
    v, f = [], []
    for sv, sf in shapes:
        f += [tuple(i + len(v) for i in p) for p in sf]
        v += [Vector(p) for p in sv]
    return finish(name, dress(name, v, f, [tex(p) for p in v], [{bone: 1.0}] * len(v), slot))


# --- slameny klobouk: vrsek i spodek, obrazek shora; sedi 1.5 cm nad temenem a vpredu je o kousek zvednuty, aby nezakryl oci
def cone(rings, n=64):
    v = [(r * math.cos(k * 2 * math.pi / n), -1.5 + r * math.sin(k * 2 * math.pi / n), z + 0.35 * math.sin(k * 2 * math.pi / n * 9) * (r > 30) - 0.05 * r * math.sin(k * 2 * math.pi / n)) for r, z in rings for k in range(n)]
    return v, [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(rings) - 1) for k in range(n)]


made.append(lone("SK_Kasa", [cone([(0.2, 208.4), (3, 207.3), (10, 204.5), (18, 201.4), (26, 198.4), (33.5, 195.7), (34.2, 194.7), (33, 194.5), (18, 199.6), (0.2, 204.8)])], "head", "Klobouk_skin02", lambda p: (0.5 + p.x / 72, 0.5 + (p.y + 1.5) / 72)))


# --- hul a prut v prave ruce; hul miri svisle dolu, prut dopredu nahoru
def held(points, n=8):
    v, f = loft(points, n)
    return v, f


grip = HAND_R.translation
made.append(lone("SK_Hul", [held([((grip.x, grip.y, 2), 1.6, 1.6), ((grip.x + 0.5, grip.y, 60), 1.5, 1.5), ((grip.x, grip.y, grip.z), 1.6, 1.6), ((grip.x - 0.6, grip.y + 0.5, 170), 1.7, 1.7), ((grip.x, grip.y - 0.4, 196), 2.4, 2.4), ((grip.x + 0.3, grip.y - 1.2, 204), 1.0, 1.0)], 10)], "hand_r", "Drevo_skin02", lambda p: (p.x / 12, p.z / 60)))
rod = [Vector((grip.x, grip.y + 25, grip.z - 12)), grip.copy(), Vector((grip.x, grip.y - 120, grip.z + 75)), Vector((grip.x, grip.y - 230, grip.z + 125)), Vector((grip.x, grip.y - 300, grip.z + 140))]
line_ = [((p.x, p.y, p.z), 0.12, 0.12) for p in (rod[-1], rod[-1] + Vector((0, -4, -120)), rod[-1] + Vector((0, -6, -262)))]
made.append(lone("SK_Prut", [held([(tuple(p), r, r) for p, r in zip(rod, (1.4, 1.5, 1.1, 0.7, 0.3))]), held(line_, 4)], "hand_r", "Drevo_skin02", lambda p: (p.x / 12, p.y / 60)))

# --- nahled na kontrolu strihu, jen procesor
if "nahled" in sys.argv:
    for o in made:
        o.modifiers.clear()
        o.parent = None
    for name, color in (("Roucho_skin02", None), ("Klobouk_skin02", "klobouk")):
        path = f"{OUT}/Latky/{'T_roucho_' + (next((a for a in sys.argv if a[0].isupper() and a.isalpha()), 'Starosta')).lower() + '_D' if name.startswith('Roucho') else 'T_klobouk_D'}.png"
        mat = bpy.data.materials[name]
        mat.use_nodes = True
        if os.path.exists(path):
            t = mat.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(path)
            mat.node_tree.links.new(t.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    DIR = f"{OUT}/Hlavy"
    who = next((a for a in sys.argv if a[0].isupper() and a.isalpha()), "Starosta")
    skeleton, head = bring("SK_Hlava_" + who)
    bpy.data.objects.remove(skeleton)
    only(head)
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    DIR = f"{OUT}/Kovar"
    for m in head.data.materials:
        m.use_nodes = True
        t, path = m.node_tree, f"{OUT}/Hlavy/" + (f"T_hlava_{who}_D.png" if m.name.startswith("M04") else "T_prameny.png" if m.name.startswith("Prameny") else "-")
        if os.path.exists(path):
            i = t.nodes.new("ShaderNodeTexImage")
            i.image = bpy.data.images.load(path)
            t.links.new(i.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"])
            if m.name.startswith("Prameny"):
                t.links.new(i.outputs[1], t.nodes["Principled BSDF"].inputs["Alpha"])
        elif m.name[:3] in ("M08", "M09"):
            t.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0
    for o in made[1:]:
        o.hide_render = True
    light = bpy.data.objects.new("slunce", bpy.data.lights.new("slunce", "SUN"))
    light.data.energy, light.rotation_euler = 3.5, (0.7, 0.25, 0.4)
    cam = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
    for o in (light, cam):
        scene.collection.objects.link(o)
    scene.camera, cam.data.type, cam.data.ortho_scale, cam.data.clip_end = cam, "ORTHO", 235, 5000
    scene.world = bpy.data.worlds.new("svet")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.6, 0.75, 1)
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 6
    scene.render.threads_mode, scene.render.threads = "FIXED", 4
    scene.render.resolution_x = scene.render.resolution_y = 420
    for k, (yaw, z, size) in enumerate(((0.45, 105, 235), (3.6, 105, 235), (-0.4, 172, 75), (1.5, 172, 75))):
        cam.data.ortho_scale = size
        cam.location = (math.sin(yaw) * 800, -math.cos(yaw) * 800, z + 75)
        cam.rotation_euler = (Vector((0, 0, z)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{DIR}/nahled_vesnican{k}.png"
        bpy.ops.render.render(write_still=True)
