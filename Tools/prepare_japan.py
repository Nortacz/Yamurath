"""Pripravi stazene japonske modely pro hru: kazdy dostane jediny material (barva se zastinenim + normala) a rozumny pocet trojuhelniku.
Spousti se v Blenderu, vysledek jde do Zdroje/Prevedeno:
blender -b --factory-startup --disable-autoexec --python prepare_japan.py -- svatyne"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

NAME = sys.argv[sys.argv.index("--") + 1]
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje")
FAB, OUT = os.path.join(ROOT, "Fab"), os.path.join(ROOT, "Prevedeno")
INN = f"{FAB}/Japanese House-836c45a6/jap_house_1.blend"
PAGODA = f"{FAB}/pagoda and cherry blossom game scene baked-1053db66/pagoda_and_cherry_blossom_game_scene_baked/source/japanese_cherrybake.glb"
os.makedirs(OUT, exist_ok=True)


def log(*a):
    print("PREP", NAME, *a, flush=True)


def load(path):
    if path.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=path, use_scripts=False)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.endswith(".glb"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif path.endswith(".usdc"):
        bpy.ops.wm.usd_import(filepath=path)
    else:
        bpy.ops.import_scene.fbx(filepath=path)


def only(*objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[-1]


def merge(keep):
    """Spoji vybrane modely do jednoho, meritko a natoceni zapece do vrcholu"""
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and keep(o)]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    new = []
    for o in objs:
        m = bpy.data.meshes.new_from_object(o.evaluated_get(depsgraph), depsgraph=depsgraph)
        m.transform(o.matrix_world)
        for uv in [u.name for u in m.uv_layers if not u.active_render]:
            m.uv_layers.remove(m.uv_layers[uv])
        (m.uv_layers[0] if m.uv_layers else m.uv_layers.new()).name = "UVMap"
        n = bpy.data.objects.new("cast", m)
        bpy.context.scene.collection.objects.link(n)
        new.append(n)
    for o in list(bpy.context.scene.objects):
        if o not in new:
            bpy.data.objects.remove(o)
    only(*new)
    if len(new) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = NAME
    return o


def triangles(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def bounds(o):
    a = np.empty(len(o.data.vertices) * 3, "f")
    o.data.vertices.foreach_get("co", a)
    a = a.reshape(-1, 3)
    return a.min(0), a.max(0)


def settle(o, scale=1.0, turn=0.0):
    """Pocatek doprostred spodku, skutecna velikost v metrech; predni strana ma mirit k -Y"""
    lo, hi = bounds(o)
    o.data.transform(Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))


def pixels(img):
    a = np.empty(img.size[0] * img.size[1] * 4, "f")
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def store(a, path):
    """Ulozi barvy (vyska, sirka, 3) tak, jak jsou, bez prevodu"""
    img = bpy.data.images.new("vystup", a.shape[1], a.shape[0])
    img.pixels.foreach_set(np.concatenate([a, np.ones((*a.shape[:2], 1))], 2).astype("f").ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()


def nodes(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree
    return m, t, next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")


def picture(name):
    """Obrazek zabaleny v souboru hostince"""
    if name not in bpy.data.images:
        with bpy.data.libraries.load(INN) as (_, dst):
            dst.images = [name]
    return bpy.data.images[name]


def math_node(t, op, *values):
    n = t.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate(values):
        if hasattr(v, "links"):
            t.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def blend(t, a, b, factor, mode="MIX"):
    n = t.nodes.new("ShaderNodeMix")
    n.data_type, n.blend_type = "RGBA", mode
    for value, pin in ((factor, n.inputs[0]), (a, n.inputs[6]), (b, n.inputs[7])):
        if hasattr(value, "links"):
            t.links.new(value, pin)
        else:
            pin.default_value = value if pin == n.inputs[0] else (*value, 1)
    return n.outputs[2]


def box_image(t, image, size, non_color=False):
    """Textura nanesena ze tri stran, takze model nepotrebuje vlastni rozvinuti; size = metry na jedno opakovani"""
    c = t.nodes.new("ShaderNodeTexCoord")
    s = t.nodes.new("ShaderNodeVectorMath")
    s.operation = "SCALE"
    s.inputs[3].default_value = 1 / size
    t.links.new(c.outputs["Object"], s.inputs[0])
    n = t.nodes.new("ShaderNodeTexImage")
    n.image, n.projection, n.projection_blend = image, "BOX", 0.2
    t.links.new(s.outputs[0], n.inputs[0])
    return n.outputs[0]


def plain(name, image, size, tint, strength=1.0):
    m, t, b = nodes(name)
    t.links.new(blend(t, box_image(t, picture(image), size), tint, strength, "MULTIPLY"), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m


def all_materials(root):
    seen, queue = set(), [m.node_tree for m in root if m and m.node_tree]
    while queue:
        t = queue.pop()
        if t in seen:
            continue
        seen.add(t)
        yield t
        queue += [n.node_tree for n in t.nodes if n.type == "GROUP" and n.node_tree]


def bake(low, high, size, reach=0.02, shade=0.75):
    """Upece barvu, zastineni a normalu do jedne textury; high = podrobny sken, nebo None = material modelu sameho"""
    if sys.argv[-1] == "nahled":
        return  # jen rychly pohled na tvar
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.render.threads_mode, sc.render.threads = "FIXED", 12
    world = bpy.data.worlds.new("svet")
    sc.world = world
    world.light_settings.distance = 0.4 if NAME in PIECES else 0.12 * max(low.dimensions)
    src = high or low
    for t in all_materials(s.material for s in src.material_slots):
        for n in list(t.nodes):
            if n.type == "UVMAP":
                # merge() nechal jedine rozvinuti pod novym jmenem, odkaz na stare by vratil nuly
                t.nodes.remove(n)
            elif n.type == "BSDF_PRINCIPLED":
                # kovova barva by se do barevne textury upekla cerna
                for l in list(n.inputs["Metallic"].links):
                    t.links.remove(l)
                n.inputs["Metallic"].default_value = 0
    if high:
        low.data.materials.clear()
        low.data.materials.append(nodes("cil")[0])
    lo, _ = bounds(low)
    bpy.ops.mesh.primitive_plane_add(size=max(low.dimensions) * 4, location=(0, 0, float(lo[2]) - 0.001))
    bpy.context.object.hide_select = False
    images = {}
    for kind, samples in (("DIFFUSE", 4), ("NORMAL", 4), ("AO", 32)):
        img = bpy.data.images.new(kind, size, size, float_buffer=False, is_data=kind != "DIFFUSE")
        for s in low.material_slots:
            t = s.material.node_tree
            n = t.nodes.new("ShaderNodeTexImage")
            n.image = img
            for other in t.nodes:
                other.select = False
            n.select = True
            t.nodes.active = n
        sc.cycles.samples = samples
        only(*([high, low] if high else [low]))
        o = dict(type=kind, margin=8, use_clear=True)
        if high:
            o.update(use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 3)
        if kind == "DIFFUSE":
            o["pass_filter"] = {"COLOR"}
        if kind == "NORMAL":
            o["normal_g"] = "NEG_Y"
        bpy.ops.object.bake(**o)
        images[kind] = img
        log("upeceno", kind)
    a, c = (np.empty(size * size * 4, "f") for _ in range(2))
    images["AO"].pixels.foreach_get(a)
    images["DIFFUSE"].pixels.foreach_get(c)
    c = c.reshape(-1, 4)
    c[:, :3] *= (1 - shade + shade * a.reshape(-1, 4)[:, :1])
    c[:, 3] = 1
    images["DIFFUSE"].pixels.foreach_set(c.ravel())
    for kind, short in (("DIFFUSE", "D"), ("NORMAL", "N")):
        images[kind].filepath_raw = f"{OUT}/T_{NAME}_{short}.png"
        images[kind].file_format = "PNG"
        images[kind].save()
    final, t, b = nodes("hotovo")
    for kind, pin in (("DIFFUSE", "Base Color"),):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = images[kind]
        t.links.new(n.outputs[0], b.inputs[pin])
    for uv in [u for u in low.data.uv_layers if u.name != "Atlas"]:
        low.data.uv_layers.remove(uv)
    low.data.materials.clear()
    low.data.materials.append(final)
    if high:
        bpy.data.objects.remove(high)
    bpy.data.objects.remove(bpy.data.objects["Plane"])


def unwrap(o, margin=0.0015):
    uv = o.data.uv_layers.new(name="Atlas")
    o.data.uv_layers.active = uv
    only(o)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    log("rozvinuto")


def simplify(high, count):
    """Kopie skenu s danym poctem trojuhelniku"""
    low = high.copy()
    low.data = high.data.copy()
    bpy.context.scene.collection.objects.link(low)
    d = low.modifiers.new("d", "DECIMATE")
    d.ratio = count / triangles(high)
    only(low)
    bpy.ops.object.modifier_apply(modifier="d")
    for uv in list(low.data.uv_layers):
        low.data.uv_layers.remove(uv)
    low.data.shade_smooth()
    log("zjednoduseno na", triangles(low))
    return low


def weld(o, distance):
    only(o)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=distance)
    bpy.ops.object.mode_set(mode="OBJECT")


def crop(o, center, radius):
    """Necha jen kruh kolem stredu"""
    a = np.empty(len(o.data.vertices) * 3, "f")
    o.data.vertices.foreach_get("co", a)
    a = a.reshape(-1, 3)
    away = np.hypot(a[:, 0] - center[0], a[:, 1] - center[1]) > radius
    # vybrane plochy z importu by pri upravach pridaly i vrcholy, ktere maji zustat
    o.data.polygons.foreach_set("select", np.zeros(len(o.data.polygons), bool))
    o.data.edges.foreach_set("select", np.zeros(len(o.data.edges), bool))
    o.data.vertices.foreach_set("select", away)
    only(o)
    bpy.context.tool_settings.mesh_select_mode = (True, False, False)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.delete(type="VERT")
    bpy.ops.object.mode_set(mode="OBJECT")


def save(o):
    lo, hi = bounds(o)
    log("trojuhelniku", triangles(o), "od", lo.round(2), "do", hi.round(2))
    only(o)
    bpy.ops.export_scene.fbx(filepath=f"{OUT}/{NAME}.fbx", use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", path_mode="STRIP", bake_anim=False)


PIECES = dict(doplnky=("plot", "soudky", "bedny", "stanek", "praporek", "studna", "lavicka"),
              vybava=("buben", "stojan", "panak", "terc", "vez", "zvon", "kadidlo", "jizo", "tabulky", "palisada", "totem", "klec", "smerovnik", "kaplicka", "lodka", "zastava"))


def save_pieces(o):
    """Kusy z doplnky() a vybava() lezi po 6 metrech vedle sebe; kazdy pujde do hry jako vlastni model se stejnou texturou"""
    parts = []
    for k, name in enumerate(PIECES[NAME]):
        p = o.copy()
        p.data = o.data.copy()
        bpy.context.scene.collection.objects.link(p)
        crop(p, (6.0 * (k + 1), 0), 2.99)
        p.name = p.data.name = name
        lo, hi = bounds(p)
        log(name, triangles(p), "trojuhelniku, od", lo.round(2), "do", hi.round(2))
        parts.append(p)
    assert sum(map(triangles, parts)) == triangles(o), "nejaky kus se pri deleni ztratil"
    only(*parts)
    bpy.ops.export_scene.fbx(filepath=f"{OUT}/{NAME}.fbx", use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", path_mode="STRIP", bake_anim=False)


def preview(o):
    """Obrazek pro kontrolu ocima"""
    sc = bpy.context.scene
    lo, hi = (Vector(v.tolist()) for v in bounds(o))
    c, r = (lo + hi) / 2, (hi - lo).length / 2
    cam = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
    sun = bpy.data.objects.new("slunce", bpy.data.lights.new("slunce", "SUN"))
    sc.collection.objects.link(cam)
    sc.collection.objects.link(sun)
    sun.data.energy, sun.rotation_euler = 3.5, (0.8, 0.2, 0.5)
    d = Vector((0.6, -1, 0.28)).normalized()
    sc.camera, cam.data.angle, cam.data.clip_end = cam, 0.7, r * 20
    cam.location, cam.rotation_euler = c + d * r * 2.9, (-d).to_track_quat("-Z", "Y").to_euler()
    sc.world = sc.world or bpy.data.worlds.new("svet")
    if sc.world.node_tree is None:
        sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.7, 0.85, 1)
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.eevee.taa_render_samples = 16
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1000, 800, 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.filepath = f"{OUT}/nahled_{NAME}.jpg"
    bpy.ops.render.render(write_still=True)
    # a jednou zblizka od predku, jak ho vidi hrac
    d = Vector((0.45, -1, 0.10)).normalized()
    cam.location, cam.data.angle = Vector((c.x, lo.y, lo.z + 2.4)) + d * 7.5, 1.1
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{OUT}/nahled_{NAME}_zblizka.jpg"
    bpy.ops.render.render(write_still=True)


def svatyne():
    """Cervena svatyne na kamenne podezdivce: ochoz se zabradlim, sin se sloupy a konzolami, valbova strecha se stity a nad schody predsunuty obly stit (karahafu). Predek k -Y."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = Castle()
    c.DARK, c.RAFTER = c.RED, 0.33                      # krokve a tramy jsou lakovane
    floor = 1.30
    # podezdivka ze dvou rad kvadru, na ni nizke sloupky ochozu
    for z, half in ((0.0, (5.25, 4.55)), (0.26, (5.05, 4.35))):
        for k, o, b in c.sides(0, 0, *half):
            n = round(2 * b / 1.15)
            for j in range(n):
                c.beam(c.BLOCK, o - 0.30, -b + (j + 0.5) * 2 * b / n, z + 0.125, 0.60, 2 * b / n - 0.015, 0.25)
    c.swatch(c.BLOCK, [(-4.6, -3.9, 0.50), (4.6, -3.9, 0.50), (4.6, 3.9, 0.50), (-4.6, 3.9, 0.50)])
    for k, o, b in c.sides(0, 0, 4.85, 4.15):
        n = round(2 * b / 1.4)
        for j in range(n + 1):
            c.beam(c.RED, o - 0.12, -b + 0.12 + j * (2 * b - 0.24) / n, 0.85, 0.20, 0.20, 0.70, True)
        c.flat(1, [(o - 0.55, -b + 0.5, 0.5), (o - 0.55, b - 0.5, 0.5), (o - 0.55, b - 0.5, 1.2), (o - 0.55, -b + 0.5, 1.2)])
        c.beam(c.RED, o - 0.08, 0, floor - 0.19, 0.18, 2 * b, 0.20)
    planks = 44
    for j in range(planks):                             # prkna podlahy vedou od sine ven k schodum
        x = lerp(-4.98, 4.98, (j + 0.5) / planks)
        c.beam(c.PLANK, x, 0, floor - 0.04, 2 * 4.98 / planks - 0.010, 8.56, 0.08, True)
    c.rail(0, 0, (4.80, 4.10), floor, gate=3.10)

    c.cell(0, 0, (3.70, 2.95), floor, 4.55, (3, 3), 0.155)
    c.hall(0, 0, (6.55, 5.75), 5.55, 10.2, 4.15, wall=(3.72, 2.97), lift=0.62)
    # predsunuty obly stit nad schody, nesou ho dva sloupy s duhovym tramem
    c.dormer(3, 0, 0, (0, 0), 0, 2.75, 7.05, 1.6, 5.02, 6.75, bell=True)
    for s in (-1, 1):
        c.column(s * 1.78, -6.35, 0.10, 4.35, 0.15)
        c.beam(c.RED, s * 1.78, -4.75, 4.05, 0.16, 3.3, 0.24, True)
    for k, o, b in c.sides(0, 0, 1.78, 6.35):
        if k == 3:
            for i in range(8):                          # duhovy tram je uprostred vys
                a, e = lerp(-2.15, 2.15, i / 8), lerp(-2.15, 2.15, (i + 1) / 8)
                za, ze = 4.02 + 0.20 * math.cos(a / 2.15 * math.pi / 2), 4.02 + 0.20 * math.cos(e / 2.15 * math.pi / 2)
                for x, turn in ((o + 0.10, False), (o - 0.10, True)):
                    q = [(x, a, za - 0.15), (x, e, ze - 0.15), (x, e, ze + 0.15), (x, a, za + 0.15)]
                    c.swatch(c.RED, q[::-1] if turn else q)
                for h, turn in ((0.15, False), (-0.15, True)):
                    q = [(o + 0.10, a, za + h), (o + 0.10, e, ze + h), (o - 0.10, e, ze + h), (o - 0.10, a, za + h)]
                    c.swatch(c.RED, q[::-1] if turn else q)
            for q in (-1.78, 1.78):
                c.cluster(o, q, 4.34, 0.40)
            c.beam(c.RED, o, 0, 5.08, 0.16, 4.6, 0.18, True)
            c.lathe(c.GOLD, 0, 0, [(0, 0.10), (0.16, 0.09), (0.21, 0.05), (0.29, 0.04), (0.30, 0.0)], 16, Matrix.Translation((o + 0.13, 0, 4.72)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
            for q in (-1, 1):
                c.swatch(c.GOLD, [(o + 0.115, q * u, 4.72 + v) for u, v in ((0.32, -0.16), (0.95, -0.24), (0.62, 0.02), (0.36, 0.22))][::q])
            rope(c, o + 0.24)
    # schody se zabradlim po stranach
    for j in range(7):
        c.beam(c.PLANK if j else c.BLOCK, 0, -4.36 - 0.335 * (6 - j), 0.05 + 0.186 * j - 0.03, 2.95, 0.40, 0.10 if j else 0.22, True)
    for s in (-1, 1):
        for a, b, z0, z1 in ((-4.30, -6.55, floor, 0.10),):
            for h, t in ((-0.02, 0.24), (0.55, 0.08), (0.92, 0.10)):
                for x, turn in ((s * 1.55 + t * 0.4, False), (s * 1.55 - t * 0.4, True)):
                    q = [(x, b, z1 + h - t / 2), (x, a, z0 + h - t / 2), (x, a, z0 + h + t / 2), (x, b, z1 + h + t / 2)]
                    c.swatch(c.RED, q[::-1] if turn else q)
                for up, turn in ((t / 2, False), (-t / 2, True)):
                    q = [(s * 1.55 - t * 0.4, b, z1 + h + up), (s * 1.55 + t * 0.4, b, z1 + h + up), (s * 1.55 + t * 0.4, a, z0 + h + up), (s * 1.55 - t * 0.4, a, z0 + h + up)]
                    c.swatch(c.RED, q[::-1] if turn else q)
            c.beam(c.RED, s * 1.55, b, 0.62, 0.17, 0.17, 1.24, True)
            c.bead(s * 1.55, b, 1.24, 0.095)
    # pokladnicka na obetiny, zvon s provazem a bile lampiony
    c.beam(c.PLANK, 0, -3.78, floor + 0.32, 1.35, 0.62, 0.56, True)
    for j in range(9):
        c.beam(c.PLANK, -0.60 + j * 0.15, -3.78, floor + 0.63, 0.06, 0.62, 0.06, True)
    for z in (0.09, 0.55):
        c.beam(c.GOLD, 0, -3.78, floor + z, 1.38, 0.65, 0.05, True)
    c.lathe(c.GOLD, 0, 0, [(0, 0.03), (0.13, 0.025), (0.14, 0)], 12, Matrix.Translation((0, -4.10, floor + 0.32)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    c.lathe(c.GOLD, 0, -5.35, [(0.03, 4.12), (0.10, 4.08), (0.17, 3.96), (0.18, 3.86), (0.13, 3.74), (0, 3.70)])
    c.lathe(c.ROPE, 0, -5.35, [(0.045, 3.72), (0.050, 2.6), (0.045, 2.25), (0.09, 2.1), (0.10, 1.95), (0, 1.94)], 10)
    for s in (-1, 1):
        lantern(c, s * 1.18, -6.30, 3.62, 0.26)
        for y in (-2.0, 2.0):
            lantern(c, s * 4.75, y, 4.25, 0.20)
    # zdobeni hrebene: zkrizene krokve na koncich a kulata polena se zlatymi cely
    for j in range(5):
        x = lerp(-3.3, 3.3, j / 4)
        c.lathe(c.IRON, 0, 0, [(0, -0.62), (0.13, -0.62), (0.16, 0), (0.13, 0.62), (0, 0.62)], 12, Matrix.Translation((x, 0, 10.62)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        for s in (-1, 1):
            c.lathe(c.GOLD, 0, 0, [(0, 0.63), (0.135, 0.63), (0.14, 0.50)], 12, Matrix.Translation((x, 0, 10.62)) @ Matrix.Rotation(s * math.pi / 2, 4, "X"))
    o = c.model()
    o.data.transform(Matrix.Scale(1.0, 4))
    return o


def rope(c, x):
    """Posvatne lano simenawa ze tri pramenu s bilymi papirovymi blesky"""
    n, m = 48, 18
    at = lambda t: Vector((x, lerp(-1.62, 1.62, t), 3.98 - 0.42 * (1 - (2 * t - 1) ** 2)))
    rings = []
    for i in range(n + 1):
        t = i / n
        d = (at(min(1, t + 0.01)) - at(max(0, t - 0.01))).normalized()
        side, up = Vector((1, 0, 0)), Vector((1, 0, 0)).cross(d)
        r = 0.055 + 0.085 * math.sin(math.pi * t) ** 0.7
        rings.append([at(t) + (side * math.cos(a) + up * math.sin(a)) * r * (0.80 + 0.20 * abs(math.cos(1.5 * (a - t * 34)))) for a in (k * math.tau / m for k in range(m))])
    for i in range(n):
        for k in range(m):
            c.round.add(len(c.f))
            c.face("lano", [rings[i][(k + 1) % m], rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % m]], [((k + a) / 9 + i / n * 2, (i + b) / n * 6) for a, b in ((1, 0), (0, 0), (0, 1), (1, 1))])
    for t in (0.14, 0.38, 0.62, 0.86):
        p = at(t) - Vector((0, 0, 0.10))
        for j in range(4):                              # kazdy dil papiru visi o kus stranou
            y0, z0 = p.y + (j % 2) * 0.09 - 0.09, p.z - 0.13 * j
            q = [(x + 0.02 * (j % 2), y0, z0 - 0.19), (x + 0.02 * (j % 2), y0 + 0.13, z0 - 0.19), (x + 0.02 * (j % 2), y0 + 0.13, z0), (x + 0.02 * (j % 2), y0, z0)]
            c.swatch(c.PALE, q)
            c.swatch(c.PALE, q[::-1])
    for t in (0.26, 0.5, 0.74):
        p = at(t)
        keep, c.at = c.at, c.at @ Matrix.Translation((p.x, p.y, p.z))
        c.lathe(c.ROPE, 0, 0, [(0.03, -0.02), (0.05, -0.16), (0.045, -0.20), (0.085, -0.48), (0, -0.46)], 10)
        c.at = keep


def lantern(c, x, y, z, r):
    """Zavesny papirovy lampion s cernymi vicky a zlatym znakem"""
    c.lathe(c.PAPER, x, y, [(r * (0.62 + 0.38 * math.sin(math.pi * k / 12) ** 0.6) * (1 - 0.025 * (k % 2)), z - r * 1.25 + r * 2.5 * k / 12) for k in range(13)], 18)
    for s in (-1, 1):
        c.lathe(c.IRON, x, y, [(0, z + s * r * 1.25 - 0.045), (r * 0.66, z + s * r * 1.25 - 0.045), (r * 0.66, z + s * r * 1.25 + 0.045), (0, z + s * r * 1.25 + 0.045)], 16, smooth=False)
    c.lathe(c.IRON, x, y, [(0.012, z + r * 1.25), (0.012, z + r * 1.25 + 0.55)], 5)
    c.lathe(c.IRON, x, y, [(0.02, z - r * 1.25), (0.055, z - r * 1.6), (0.05, z - r * 2.4), (0, z - r * 2.4)], 8)


# pudorysy strech ve skenu hradu (metry) a o kolik je kolem nich jeste kamenna podezdivka
class Castle:
    """Sklada hrad ze sten a strech do jednoho modelu. Kazdy kus se kresli v soustave, kde +X miri ven ze zdi a +Y doprava pri pohledu zvenku; texturu opakuje podle skutecnych metru."""
    SIZE = (2.1, 4.0, 2.0, 6.0)                         # kolik metru je jedno opakovani: tasky, omitka, prkna, kamen
    RED, GOLD, DARK, BLOCK, IRON, PAPER, RIDGE, PALE, GREEN, ROPE, PLANK = range(11)
    SKINS = (("lak", 2.0), ("zlato", 1.0), ("tram", 1.6), ("kvadr", 2.5), ("zelezo", 1.0), ("papir", 1.0), ("keramika", 1.6), ("hrad1", 4.0), ("zelen", 1.6), ("lano", 0.5), ("prkno", 1.6))
    shift = (0.0, 0.0)                                  # kazdy hranol ma jine misto textury, aby byly videt spary mezi kameny
    RAFTER = 0.62                                       # rozestup krokvi

    def __init__(self):
        self.at, self.v, self.f, self.uv, self.mat, self.round = Matrix(), [], [], [], [], set()

    def face(self, mat, points, uvs):
        n = len(self.v)
        self.v += [self.at @ Vector(p) for p in points]
        self.f.append(tuple(range(n, n + len(points))))
        self.uv += uvs
        self.mat.append(mat)

    def flat(self, mat, points):
        """Svisla plocha: textura podle sirky a vysky"""
        s = self.SIZE[mat]
        self.face(mat, points, [((p[0] + p[1]) / s, p[2] / s) for p in points])

    def swatch(self, cell, points):
        """Kus z povrchu SKINS[cell] ve skutecnem meritku; leta dreva bezi podel delsi strany"""
        name, size = self.SKINS[cell]
        p = [Vector(q) for q in points]
        a, b = p[1] - p[0], p[2] - p[1]
        along = (b if b.length > a.length else a).normalized()
        side = a.cross(b).normalized().cross(along)
        self.face(name, points, [(q.dot(side) / size + self.shift[0], q.dot(along) / size + self.shift[1]) for q in p])

    def beam(self, cell, x, y, z, sx, sy, sz, back=False):
        """Hranol, stred a rozmery; zadni strana u zdi neni videt"""
        spot = self.at @ Vector((x, y, z))
        self.shift = (math.sin(spot.dot((12.99, 78.23, 37.72))) * 43758.5 % 1, math.sin(spot.dot((26.65, 11.13, 91.7))) * 43758.5 % 1)
        x0, x1, y0, y1, z0, z1 = x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2, z - sz / 2, z + sz / 2
        for q in ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], [(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)], [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
                  [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]) + (([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],) if back else ()):
            self.swatch(cell, q)
        self.shift = (0.0, 0.0)

    def sides(self, x, y, a, b):
        """Postupne natoci soustavu ke ctyrem stranam obdelniku; vraci cislo strany, vzdalenost zdi od stredu a pulku jeji sirky"""
        base = self.at.copy()
        for k in range(4):
            self.at = base @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(k * math.pi / 2, 4, "Z")
            yield (k, a, b) if k % 2 == 0 else (k, b, a)
        self.at = base

    def turned(self, angle):
        """Soustava otocena kolem svisle osy"""
        c = Castle()
        c.__dict__ = dict(self.__dict__, at=self.at @ Matrix.Rotation(angle, 4, "Z"))
        return c

    def slope(self, point, limit, ts, ribs=True, under=False, across=10):
        """Kus strechy: point(y, t) je misto na ni (t = 0 nahore, 1 u okapu), limit(t) krajni y. Tasky jsou v texture a oble rady navic i ve tvaru."""
        s, down = self.SIZE[0], [0.0]
        for a, b in zip(ts, ts[1:]):
            down.append(down[-1] + (Vector(point(0, b)) - Vector(point(0, a))).length)
        rows = [[lerp(*limit(t), k / across) for k in range(across + 1)] for t in ts]
        for j in range(len(ts) - 1):
            for k in range(across):
                q = [(rows[j + 1][k], j + 1), (rows[j + 1][k + 1], j + 1), (rows[j][k + 1], j), (rows[j][k], j)]
                if abs(q[0][0] - q[1][0]) + abs(q[2][0] - q[3][0]) < 1e-4:
                    continue
                self.face(0, [point(y, ts[i]) for y, i in q], [(y / s, (down[-1] - down[i]) / s) for y, i in q])
                if under:
                    self.swatch(self.DARK, [Vector(point(y, ts[i])) - Vector((0, 0, 0.14)) for y, i in reversed(q)])
        if not ribs:
            return
        lo, hi = min(limit(t)[0] for t in ts), max(limit(t)[1] for t in ts)
        fine = [lerp(ts[0], ts[-1], k / 60) for k in range(61)]
        for k in range(math.ceil(lo / 0.35 - 0.5), math.floor(hi / 0.35 - 0.5) + 1):
            y = (k + 0.5) * 0.35
            inside = [t for t in fine if limit(t)[0] + 0.05 <= y <= limit(t)[1] - 0.05]
            if len(inside) < 4:
                continue
            steps = [lerp(inside[0], inside[-1], i / 4) for i in range(5)]
            line = [Vector(point(y, t)) for t in steps]
            along = [np.interp(t, ts, down) for t in steps]
            ring = [(-0.080, -0.01), (-0.052, 0.062), (0.052, 0.062), (0.080, -0.01)]
            for i in range(4):
                for (a, za), (b, zb) in zip(ring, ring[1:]):
                    self.face(0, [line[i + 1] + Vector((0, a, za)), line[i + 1] + Vector((0, b, zb)), line[i] + Vector((0, b, zb)), line[i] + Vector((0, a, za))],
                              [((y + o) / s, (down[-1] - along[w]) / s) for o, w in ((a, i + 1), (b, i + 1), (b, i), (a, i))])
            if inside[-1] > ts[-1] - 1e-6:              # kulate celo posledni tasky
                e = line[-1] + Vector((0.02, 0, 0))
                self.swatch(self.RIDGE, [e + Vector((0, 0.085 * math.cos(n * math.pi / 3), 0.085 * math.sin(n * math.pi / 3) - 0.01)) for n in range(6)])

    def ridge(self, line, width=0.34, height=0.42, end=True):
        """Hreben z tasek podel lomene cary, na konci celo se zlatym znakem"""
        line = [Vector(p) for p in line]
        ring = []
        for i, p in enumerate(line):
            d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            side = Vector((-d.y, d.x, 0)).normalized() * width / 2
            ring.append([p + side * k + Vector((0, 0, h * height)) for k, h in ((1, -0.35), (1, 0.55), (0.55, 0.95), (-0.55, 0.95), (-1, 0.55), (-1, -0.35))])
        for a, b in zip(ring, ring[1:]):
            for k in range(5):
                self.swatch(self.RIDGE, [a[k], b[k], b[k + 1], a[k + 1]][::-1])
        if end:
            d = (line[-1] - line[-2]).normalized()
            side, p = Vector((-d.y, d.x, 0)).normalized(), line[-1] + d * 0.02
            for w, lo, hi, out, cell in ((width * 0.85, -0.45, 1.75, 0.16, self.RIDGE), (width * 0.42, 0.15, 1.0, 0.20, self.GOLD)):
                c = [p + side * a * w + Vector((0, 0, h * height)) for a, h in ((-1, lo), (1, lo), (1, hi * 0.72), (0, hi), (-1, hi * 0.72))]
                front = [q + Vector((d.x, d.y, 0)).normalized() * out for q in c]
                self.swatch(cell, front[::-1])
                self.swatch(cell, c)
                for k in range(5):
                    self.swatch(cell, [front[k], front[(k + 1) % 5], c[(k + 1) % 5], c[k]])

    def skirt(self, x, y, outer, low, inner, high, lift=0.55, wall=None):
        """Valbova strecha dokola: okap outer ve vysce low, nahore obdelnik inner ve vysce high; rohy se zvedaji. wall = zed pod ni, k te vede podbiti s krokvemi"""
        ts = [k / 6 for k in range(7)]
        for k, o, half in self.sides(x, y, *outer):
            i, top = inner[k % 2], inner[1 - k % 2]
            limit = lambda t: (-lerp(top, half, t), lerp(top, half, t))
            up = lambda q, t: lift * t * t * min(1.0, abs(q) / half) ** 5
            point = lambda q, t: (lerp(i, o, t), q, low + (high - low) * (1 - t) ** CURVE + up(q, t))
            self.slope(point, limit, ts)
            if k % 2 == 0:
                for s in (-1, 1):
                    self.ridge([point(limit(t)[0] * s, t) for t in ts], 0.30, 0.34)
            # celo okapu: tasky, pod nimi bila rimsa
            n = 12
            for a, b in ((lerp(-half, half, j / n), lerp(-half, half, (j + 1) / n)) for j in range(n)):
                for cell, x0, z0, z1 in ((self.RIDGE, 0.0, -0.13, 0.0), (self.PALE, -0.10, -0.32, -0.12)):
                    self.swatch(cell, [(o + x0, a * (o + x0) / o, low + up(a, 1) + z0), (o + x0, b * (o + x0) / o, low + up(b, 1) + z0), (o + x0, b * (o + x0) / o, low + up(b, 1) + z1), (o + x0, a * (o + x0) / o, low + up(a, 1) + z1)])
                if wall:
                    w, side = wall[k % 2] - 0.05, wall[1 - k % 2] - 0.05
                    q = [(o, a), (w, a / half * side), (w, b / half * side), (o, b)]
                    self.face(1, [(px, py, low + (up(py, 1) - 0.30 if px == o else 0.20)) for px, py in q], [(px / 4, py / 4) for px, py in q])
            if wall:
                w, side = wall[k % 2], wall[1 - k % 2]
                # krokve az do rohu, tam zacinaji na narozni krokvi
                count = int(2 * half / self.RAFTER)
                rafters = [(-half + 0.15 + j * (2 * half - 0.3) / count,) * 2 for j in range(count + 1)] + [(side, half - 0.1)]
                for q, end in rafters:
                    from_x = lerp(w - 0.1, o, max(0.0, (abs(q) - side) / (half - side)))
                    fall = (from_x - w) / (o - w)
                    a, b = Vector((from_x, q, lerp(low + 0.12, low - 0.36, fall) + up(q, 1) * fall)), Vector((o - 0.16, end, low - 0.36 + up(end, 1)))
                    d, h = Vector((0, 0.07 if q == end else 0.13, 0)), Vector((0, 0, 0.17))
                    self.swatch(self.DARK, [b - d, b + d, b + d + h, b - d + h])
                    self.swatch(self.DARK, [a - d, a + d, b + d, b - d])
                    self.swatch(self.DARK, [a + d, a + d + h, b + d + h, b + d])
                    self.swatch(self.DARK, [b - d, b - d + h, a - d + h, a - d])

    def gable(self, x0, x1, width, base, top, wall, both=False, bell=False, below=0.0, split=1.0, deep=0.42):
        """Sedlova strecha s hrebenem podel X od x0 do x1 a stitem vpredu ve vysce base az top. split < 1 = jen horni cast profilu, zbytek kresli skirt(). wall = kde za okrajem stoji stitova zed"""
        shape = (lambda t: 0.5 + 0.5 * math.cos(math.pi * t)) if bell else (lambda t: (1 - t) ** CURVE)
        z = lambda y: base + (top - base) * shape(min(1.0, abs(y) / width))
        reach = width * split
        ts = [split * k / 6 for k in range(7)]
        for turn, limit in ((math.pi / 2, (-x1, -x0)), (-math.pi / 2, (x0, x1))):
            c = self.turned(turn)
            c.slope(lambda q, t: (t * width, q, z(t * width)), lambda t: limit, ts, under=True, across=2)
            c.beam(self.RIDGE, reach, sum(limit) / 2, z(reach) - 0.08, 0.10, limit[1] - limit[0], 0.14)
        self.ridge([(x0, 0, top + 0.05), (lerp(x0, x1, 0.5), 0, top + 0.05), (x1, 0, top + 0.12)], 0.40, 0.55)
        for turn, front, back in ((0, x1, wall), (math.pi, -x0, wall))[:2 if both else 1]:
            c = self.turned(turn)
            n, w = 10, front - back
            ys = [lerp(-reach, reach, k / n) for k in range(n + 1)]
            for a, b in zip(ys, ys[1:]):
                za, zb = z(a) - 0.10, z(b) - 0.10
                low = base - below
                c.flat(1, [(w, a, low), (w, b, low), (w, b, zb), (w, a, za)])
                # stitove prkno s okrajem dole zlatym
                for x, h, cell in ((front - 0.06, deep, self.DARK), (front - 0.02, 0.12, self.PALE)):
                    c.swatch(cell, [(x, a, za - h), (x, b, zb - h), (x, b, zb), (x, a, za)])
                    c.swatch(cell, [(x - 0.1, a, za - h), (x - 0.1, b, zb - h), (x, b, zb - h), (x, a, za - h)])
                    c.swatch(cell, [(x - 0.1, b, zb - h), (x - 0.1, a, za - h), (x - 0.1, a, za), (x - 0.1, b, zb)])
            # tramovi ve stitu, zlaty privesek a kovani na koncich prken
            for k in range(1, 4):
                h = lerp(base, top, 0.10 + 0.24 * (k - 1))
                span = next(y for y in (reach * j / 40 for j in range(40, -1, -1)) if z(y) - 0.45 > h or y == 0)
                if span > 0.4:
                    c.beam(self.DARK, w + 0.05, 0, h, 0.10, 2 * span, 0.16)
            c.beam(self.DARK, w + 0.05, 0, (base + top - 0.5) / 2, 0.12, 0.20, top - 0.5 - base)
            s, h = min(1.0, (top - base) / 3.0), top - 0.62
            c.swatch(self.GOLD, [(front + 0.01, s * y, h + s * q) for y, q in ((0, -0.62), (0.30, -0.38), (0.42, 0.0), (0.20, 0.24), (-0.20, 0.24), (-0.42, 0.0), (-0.30, -0.38))])
            for q in (-1, 1):
                y = q * reach * 0.94
                c.beam(self.GOLD, front - 0.05, y, z(y) - 0.10 - deep / 2, 0.12, 0.34 if width > 3 else 0.16, deep * 0.94)

    def base(self, x, y, bottom, top, low, high):
        """Prohnuta kamenna podezdivka, na narozich dlouhe kvadry stridave na jednu a na druhou stranu"""
        n = 8
        for k, a, b in self.sides(x, y, *bottom):
            ta, tb = (top[0], top[1]) if k % 2 == 0 else (top[1], top[0])
            grow = lambda z: ((high - z) / (high - low)) ** 1.7
            wide = lambda z: (ta + (a - ta) * grow(z), tb + (b - tb) * grow(z))
            zs = [lerp(low, high, j / n) for j in range(n + 1)]
            for z0, z1 in zip(zs, zs[1:]):
                (o0, h0), (o1, h1) = wide(z0), wide(z1)
                q = [(o0, -h0, z0), (o0, h0, z0), (o1, h1, z1), (o1, -h1, z1)]
                self.face(3, q, [(p[1] / 6, p[2] / 6) for p in q])
            rows = round((high - low) / 0.72)
            for j in range(rows):
                z0, z1 = lerp(low, high, j / rows) + 0.02, lerp(low, high, (j + 1) / rows) - 0.02
                (o0, h0), (o1, h1) = wide(z0), wide(z1)
                for s in (-1, 1):
                    # na sousedni zdi je ve stejne rade kvadr druhe delky, dohromady tvori jeden kamen
                    w = 1.75 if (j + (s > 0) + k) % 2 else 0.95
                    e = 0.06
                    q = [(o0 + e, s * (h0 + e), z0), (o0 + e, s * (h0 - w), z0), (o1 + e, s * (h1 - w), z1), (o1 + e, s * (h1 + e), z1)]
                    q = q if s < 0 else [q[1], q[0], q[3], q[2]]
                    self.swatch(self.BLOCK, q)
                    i = [Vector(p) - Vector((e, 0, 0)) for p in (q[1], q[2]) ] if s < 0 else [Vector(p) - Vector((e, 0, 0)) for p in (q[0], q[3])]
                    self.swatch(self.BLOCK, [q[1], i[0], i[1], q[2]] if s < 0 else [i[0], q[0], q[3], i[1]])
                    self.swatch(self.BLOCK, [q[3], q[2], Vector(q[2]) - Vector((e, 0, 0)), Vector(q[3]) - Vector((e, 0, 0))])
            self.beam(self.BLOCK, top[k % 2] - 0.35, 0, high - 0.06, 0.95, 2 * tb + 0.2, 0.16)

    def storey(self, x, y, half, low, high, boards=1.3, bay=1.9, skip=()):
        """Patro: bila omitka, dole prkna, tmave tramy a okna s mrizi. skip = (strana, pole), kde okno neni"""
        for k, o, b in self.sides(x, y, *half):
            self.flat(1, [(o, -b, low), (o, b, low), (o, b, high), (o, -b, high)])
            if boards:
                self.flat(2, [(o + 0.06, -b - 0.06, low), (o + 0.06, b + 0.06, low), (o + 0.06, b + 0.06, low + boards), (o + 0.06, -b - 0.06, low + boards)])
            for z, h, d in ((low + 0.08, 0.20, 0.14), (low + boards, 0.13, 0.13), (high - 0.42, 0.20, 0.12)):
                self.beam(self.DARK, o + d / 2, 0, z, d, 2 * b + 2 * d, h)
            count = max(1, round(2 * b / bay))
            step = 2 * b / count
            for j in range(count + 1):
                self.beam(self.DARK, o + 0.03, -b + j * step, (low + high) / 2, 0.16 if 0 < j < count else 0.24, 0.17 if 0 < j < count else 0.26, high - low)
            z0, z1 = low + boards + 0.22, high - 0.68
            if z1 - z0 < 0.5:
                continue
            for j in range(count):
                if j % 2 == count % 2 or (k, j) in skip:
                    continue
                q, w = -b + (j + 0.5) * step, min(1.15, step - 0.5)
                self.swatch(self.IRON, [(o + 0.03, q - w / 2, z0), (o + 0.03, q + w / 2, z0), (o + 0.03, q + w / 2, z1), (o + 0.03, q - w / 2, z1)])
                for s in (-1, 1):
                    self.beam(self.DARK, o + 0.06, q + s * w / 2, (z0 + z1) / 2, 0.12, 0.10, z1 - z0 + 0.1)
                    self.beam(self.DARK, o + 0.07, q, (z0 + z1) / 2 + s * (z1 - z0) / 2, 0.14, w + 0.22, 0.10)
                for i in range(5):
                    self.beam(self.PALE, o + 0.07, q - w / 2 + (i + 1) * w / 6, (z0 + z1) / 2, 0.07, 0.075, z1 - z0)

    def balcony(self, x, y, half, z):
        """Ochoz s cervenym zabradlim kolem posledniho patra"""
        for k, o, b in self.sides(x, y, *half):
            self.beam(self.DARK, o - 0.6, 0, z, 1.2, 2 * b, 0.18)
            count = round(2 * b / 1.5)
            for j in range(count + 1):
                self.beam(self.RED, o - 0.12, -b + 0.12 + j * (2 * b - 0.24) / count, z + 0.55, 0.12, 0.12, 0.95 if 0 < j < count else 1.25, back=True)
            for h, t in ((0.35, 0.07), (0.65, 0.07), (0.98, 0.11)):
                self.beam(self.RED, o - 0.12, 0, z + h, t, 2 * b + 0.3 * (h > 0.9), t, back=True)

    def hall(self, x, y, outer, low, top, gable, turn=0.0, lift=0.55, wall=None, over=0.55):
        """Horni strecha irimoja: dole valba, nahore sedlo s hrebenem podel X a stity; gable = pulka delky hrebene"""
        keep, self.at = self.at.copy(), self.at @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(turn, 4, "Z")
        part = 0.52                                     # kolik sirky bere sedlo
        inner = (gable, outer[1] * part)
        middle = low + (top - low) * (1 - part) ** CURVE
        self.skirt(0, 0, outer, low, inner, middle, lift, wall)
        self.gable(-gable - over, gable + over, outer[1], low, top, over + 0.02, both=True, split=part, below=low - middle + 0.2)
        self.at = keep

    def dormer(self, k, x, y, half, along, width, out, back, low, high, bell=False):
        """Stit na strese strany k: stred along od osy zdi, vpredu ve vzdalenosti out, hreben zajizdi do zdi za nim"""
        for side, o, b in self.sides(x, y, *half):
            if side == k:
                keep, self.at = self.at.copy(), self.at @ Matrix.Translation((0, along, 0))
                self.gable(back, out, width, low, high, 0.55, bell=bell, deep=0.34, below=0.6)
                self.at = keep

    def fish(self, x, y, z, turn):
        """Zlaty sacihoko na konci hrebene: hlava dole, ocas nahoru"""
        keep, self.at = self.at.copy(), self.at @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z")
        path = [(0.0, 0.0, 0.10), (0.16, 0.22, 0.27), (0.20, 0.50, 0.29), (0.08, 0.80, 0.23), (-0.10, 1.08, 0.16), (-0.18, 1.32, 0.10)]
        rings = [[(px + r * math.cos(a) * 0.9, r * 0.75 * math.sin(a), pz + r * 0.3 * math.cos(a)) for a in (j * math.pi / 3 for j in range(6))] for px, pz, r in path]
        for a, b in zip(rings, rings[1:]):
            for j in range(6):
                self.swatch(self.GOLD, [a[j], a[(j + 1) % 6], b[(j + 1) % 6], b[j]])
        for s in (-1, 1):
            tail = [(-0.18, 0, 1.25), (-0.10, s * 0.42, 1.72), (-0.30, s * 0.10, 1.62)]
            fin = [(0.10, s * 0.18, 0.45), (0.02, s * 0.52, 0.75), (-0.05, s * 0.16, 0.85)]
            for t in (tail, fin):
                self.swatch(self.GOLD, t)
                self.swatch(self.GOLD, t[::-1])
        self.at = keep

    def door(self, k, x, y, half, along, low, width, height):
        """Dvoukridla vrata s kovanim a schodem"""
        for side, o, b in self.sides(x, y, *half):
            if side != k:
                continue
            self.beam(self.DARK, o + 0.12, along, low + height + 0.18, 0.34, width + 0.9, 0.36)
            for s in (-1, 1):
                self.beam(self.DARK, o + 0.12, along + s * (width / 2 + 0.16), low + height / 2, 0.34, 0.32, height)
                q = [along + s * 0.02, along + s * width / 2]
                q.sort()
                self.flat(2, [(o + 0.14, q[0], low), (o + 0.14, q[1], low), (o + 0.14, q[1], low + height), (o + 0.14, q[0], low + height)])
                for h in (0.18, 0.5, 0.82):
                    self.beam(self.IRON, o + 0.16, sum(q) / 2, low + height * h, 0.05, width / 2 - 0.12, 0.13)
                    for j in range(4):
                        self.beam(self.GOLD, o + 0.20, lerp(q[0], q[1], (j + 0.5) / 4), low + height * h, 0.05, 0.07, 0.07)
            self.beam(self.IRON, o + 0.18, along, low + height * 0.5, 0.08, 0.30, 0.16)
            for j in range(12):
                self.beam(self.BLOCK, o + 0.45 + 0.30 * j, along, low - 0.12 - 0.24 * j, 0.90, width + 1.0, 0.24)


    # --- svatyne a pagoda ---------------------------------------------------------

    def lathe(self, cell, x, y, profile, n=14, axis=None, smooth=True):
        """Rotacni tvar: profile = (polomer, vyska), axis = natoceni osy; textura obiha po obvodu"""
        name, size = self.SKINS[cell]
        spin = Matrix.Translation((x, y, 0)) @ (axis or Matrix())
        ring = [[spin @ Vector((r * math.cos(k * math.tau / n), r * math.sin(k * math.tau / n), z)) for k in range(n)] for r, z in profile]
        down = [0.0]
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            down.append(down[-1] + math.hypot(r1 - r0, z1 - z0))
        wide = max(1, round(max(r for r, _ in profile) * math.tau / size * 4)) / 4 / n
        for i, (a, b) in enumerate(zip(ring, ring[1:])):
            for k in range(n):
                q, uv = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], [(k * wide, down[i] / size), ((k + 1) * wide, down[i] / size), ((k + 1) * wide, down[i + 1] / size), (k * wide, down[i + 1] / size)]
                if profile[i][0] < 1e-5:
                    q, uv = q[1:], uv[1:]
                elif profile[i + 1][0] < 1e-5:
                    q, uv = q[:3], uv[:3]
                if smooth:
                    self.round.add(len(self.f))
                self.face(name, q, uv)

    def column(self, x, y, z0, z1, r, cell=None):
        """Kulaty sloup na kamenne patce, nahore a dole zlacena obruc"""
        self.lathe(self.RED if cell is None else cell, x, y, [(r, z0), (r, z1)])
        self.lathe(self.BLOCK, x, y, [(r * 1.55, z0 - 0.05), (r * 1.50, z0 + 0.05), (r * 1.15, z0 + 0.10), (r, z0 + 0.10)])
        for a, h in ((z0 + 0.10, 0.16), (z1 - 0.34, 0.13)):
            self.lathe(self.GOLD, x, y, [(r, a), (r * 1.06, a + 0.01), (r * 1.06, a + h), (r, a + h + 0.01)])

    def bead(self, x, y, z, r):
        """Zlata cibulka na sloupku zabradli"""
        self.lathe(self.GOLD, x, y, [(r * 0.9, z), (r * 0.9, z + r * 0.8), (r * 0.6, z + r * 1.0), (r * 1.05, z + r * 1.9), (r * 0.75, z + r * 2.8), (0, z + r * 3.6)], 10)

    def cluster(self, o, q, z, reach=0.62):
        """Konzola nad sloupem (tokjo): kostky a ramena ve dvou patrech, konce bile"""
        self.beam(self.RED, o, q, z + 0.12, 0.40, 0.40, 0.22, True)
        for lift, wide, out in ((0.30, 1.05, reach * 0.5), (0.60, 1.45, reach)):
            self.beam(self.RED, o + 0.02, q, z + lift, 0.15, wide, 0.16, True)
            self.beam(self.RED, o + out / 2, q, z + lift, out + 0.2, 0.15, 0.16, True)
            self.beam(self.PALE, o + out + 0.105, q, z + lift, 0.012, 0.13, 0.14)
            for s in (-1, 0, 1):
                self.beam(self.RED, o + 0.02, q + s * (wide / 2 - 0.11), z + lift + 0.14, 0.22, 0.22, 0.13, True)
            self.beam(self.RED, o + out, q, z + lift + 0.14, 0.22, 0.22, 0.13, True)

    def lattice(self, o, q, z0, z1, w, cell, back, step=0.13, cross=0):
        """Okno: podklad a pred nim svisle latky, pripadne i vodorovne"""
        self.swatch(back, [(o, q - w / 2, z0), (o, q + w / 2, z0), (o, q + w / 2, z1), (o, q - w / 2, z1)])
        n = max(2, round(w / step))
        for i in range(1, n):
            self.beam(cell, o + 0.035, q - w / 2 + i * w / n, (z0 + z1) / 2, 0.045, 0.05 if back != self.PAPER else 0.028, z1 - z0)
        for i in range(1, cross):
            self.beam(cell, o + 0.03, q, lerp(z0, z1, i / cross), 0.035, w, 0.028)
        for s in (-1, 1):
            self.beam(self.RED, o + 0.04, q + s * (w / 2 + 0.05), (z0 + z1) / 2, 0.12, 0.11, z1 - z0 + 0.2)
            self.beam(self.RED, o + 0.04, q, (z0 + z1) / 2 + s * ((z1 - z0) / 2 + 0.05), 0.13, w + 0.3, 0.11)

    def cell(self, x, y, half, low, high, bays, radius, open_sides=(3,), reach=0.62, clusters=True):
        """Patro svatyne: kulate cervene sloupy, bile pole, zelena okna s latkami, dvere s papirem, zlate kovani a nahore konzoly"""
        for k, o, b in self.sides(x, y, *half):
            n = bays[k % 2]
            step = 2 * b / n
            self.flat(1, [(o, -b, low), (o, b, low), (o, b, high), (o, -b, high)])
            for j in range(n):                         # posledni sloup patri dalsi strane
                self.column(o, -b + j * step, low, high, radius)
            tall = high - low
            for z, h, d in ((low + 0.13, 0.24, 0.20), (low + 0.30 * tall, 0.15, 0.17), (high - 0.25 * tall, 0.17, 0.19), (high - 0.10, 0.20, 0.20)):
                self.beam(self.RED, o + d / 2 - 0.02, 0, z, d, 2 * b, h)
                for j in range(n + 1):
                    self.lathe(self.GOLD, 0, 0, [(0, 0.055), (0.05, 0.05), (0.085, 0.02), (0.09, 0)], 6, Matrix.Translation((o + max(d - 0.02, radius), -b + j * step, z)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), False)
            for j in range(n):
                q, w = -b + (j + 0.5) * step, step - 2 * radius
                z0, z1 = low + 0.30 * tall + 0.18, high - 0.25 * tall - 0.18
                if n % 2 and j == n // 2 and k in open_sides:
                    z0 = low + 0.27
                    for s in (-1, 1):
                        self.beam(self.DARK, o + 0.06, q + s * w / 4, (z0 + z1) / 2, 0.06, w / 2 - 0.02, z1 - z0)
                        self.lattice(o + 0.10, q + s * w / 4, lerp(z0, z1, 0.32), z1 - 0.10, w / 2 - 0.22, self.DARK, self.PAPER, 0.12, 6)
                        for h in (0.06, 0.22):
                            self.beam(self.GOLD, o + 0.10, q + s * w / 4, lerp(z0, z1, h), 0.02, w / 2 - 0.10, 0.045)
                        self.lathe(self.GOLD, 0, 0, [(0, 0.05), (0.05, 0.045), (0.07, 0.0)], 10, Matrix.Translation((o + 0.09, q + s * 0.10, lerp(z0, z1, 0.27))) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
                elif z1 - z0 > 0.45:
                    self.lattice(o + 0.03, q, z0, z1, min(w - 0.24, 1.5), self.GREEN, self.IRON, 0.115)
                # zabi noha mezi konzolami
                if clusters and w > 1.0:
                    self.beam(self.RED, o + 0.05, q, high + 0.36, 0.10, 0.12, 0.50)
                    self.swatch(self.GOLD, [(o + 0.13, q + u, high + 0.28 + v) for u, v in ((-0.20, -0.14), (0.20, -0.14), (0.14, 0.06), (0, 0.16), (-0.14, 0.06))])
            if clusters:
                self.flat(1, [(o, -b, high), (o, b, high), (o, b, high + 1.25), (o, -b, high + 1.25)])
                for j in range(n + 1):
                    self.cluster(o, -b + j * step, high, reach)
                self.beam(self.RED, o + reach, 0, high + 0.90, 0.17, 2 * (b + reach) + 0.4, 0.18, True)

    def rail(self, x, y, half, z, gate=0.0, height=0.95):
        """Cervene zabradli se zlatymi cibulkami; gate = sirka pruchodu vpredu (strana -Y)"""
        for k, o, b in self.sides(x, y, *half):
            runs = [(-b, -gate / 2), (gate / 2, b)] if gate and k == 3 else [(-b, b)]
            for a, c in runs:
                n = max(1, round((c - a) / 1.45))
                for j in range(n + (1 if c < b else 0)):
                    q = lerp(a, c, j / n)
                    end = j in (0, n)
                    self.beam(self.RED, o, q, z + (height + 0.12 * end) / 2, 0.13, 0.13, height + 0.12 * end, True)
                    if end:
                        self.bead(o, q, z + height + 0.12, 0.075)
                for h, t in ((0.22, 0.08), (0.56, 0.07), (height - 0.04, 0.10)):
                    self.beam(self.RED, o, (a + c) / 2, z + h, t, c - a, t, True)

    def model(self):
        """Hotovy model; kazdy povrch je vlastni material se jmenem podle LOOKS v make_nature.py"""
        names = sorted({f"hrad{m}" if isinstance(m, int) else m for m in self.mat})
        m = bpy.data.meshes.new(NAME)
        m.from_pydata(self.v, [], self.f)
        m.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(self.uv, "f").ravel())
        for n in names:
            m.materials.append(look(n))
        m.polygons.foreach_set("material_index", [names.index(f"hrad{k}" if isinstance(k, int) else k) for k in self.mat])
        m.polygons.foreach_set("use_smooth", [k in self.round for k in range(len(self.f))])
        o = bpy.data.objects.new(NAME, m)
        bpy.context.scene.collection.objects.link(o)
        b = bmesh.new()
        b.from_mesh(m)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0004)
        b.to_mesh(m)
        b.free()
        return o


CURVE = 1.32                                            # jak moc jsou strechy prohnute
# odstiny jen pro nahled v Blenderu, ve hre plati LOOKS v make_nature.py: povrch -> (textura, nasobek barvy)
TINT = dict(tram=("tram", (0.30, 0.20, 0.14)), prkno=("tram", (0.58, 0.38, 0.25)), zelezo=("keramika", (0.25, 0.25, 0.28)), keramika=("keramika", (0.36, 0.385, 0.43)), dlazba=("kvadr", (0.34, 0.33, 0.32)), kvadr=("kvadr", (0.62, 0.62, 0.62)), hrad0=("hrad0", (0.72, 0.74, 0.78)), hrad1=("hrad1", (0.86, 0.86, 0.86)), zelen=("tram", (0.20, 0.55, 0.36)), lano=("lano", (1, 1, 1)), hlina=("hrad1", (0.72, 0.50, 0.34)))


def look(name):
    """Material s opakovatelnou texturou z draw_castle.py"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    texture, tint = TINT.get(name, (name, (1, 1, 1)))
    m, t, b = nodes(name)
    n = t.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(f"{OUT}/T_{texture}_D.png", check_existing=True)
    t.links.new(blend(t, n.outputs[0], tint, 1.0, "MULTIPLY"), b.inputs["Base Color"])
    return m


def dress(o, looks, size=2048):
    """Prevlece dum: casti s materialem v looks = {material: (povrch, metru na opakovani)} dostanou opakovatelnou texturu ve skutecnem meritku, takze jsou ostre i zblizka. Zbytek (drobnosti, napisy) se jako drive upece do jedne textury T_{NAME}."""
    m = o.data
    named = [s.material.name if s.material else "" for s in o.material_slots]
    pick = [looks.get(n) or looks.get(n.split(".")[0]) for n in named]
    wanted = np.array([p is not None for p in pick])
    slot = np.empty(len(m.polygons), "i4")
    m.polygons.foreach_get("material_index", slot)
    rest = None
    if not wanted[slot].all():
        rest = o.copy()
        rest.data = m.copy()
        bpy.context.scene.collection.objects.link(rest)
    for piece, drop in ((o, ~wanted[slot]), (rest, wanted[slot])):
        if piece:
            b = bmesh.new()
            b.from_mesh(piece.data)
            b.faces.ensure_lookup_table()
            bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(drop)], context="FACES")
            b.to_mesh(piece.data)
            b.free()
    if rest:
        unwrap(rest)
        bake(rest, None, size)
        rest.data.uv_layers[0].name = "UVMap"
        rest.data.materials[0].name = NAME
    metric(o, pick)
    if rest:
        only(rest, o)
        bpy.ops.object.join()
    log("prevleceno", triangles(o), [s.material.name for s in o.material_slots])
    return o


def metric(o, pick):
    """Rozvinuti v metrech: leta dreva podel nejdelsi hrany plochy (ctvercove plochy podle celeho kusu), kazdy samostatny kus z jineho mista textury"""
    m = o.data
    only(o)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.tris_convert_to_quads(face_threshold=0.05, shape_threshold=0.6)
    bpy.ops.object.mode_set(mode="OBJECT")
    co = np.empty(len(m.vertices) * 3, "f")
    m.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    _, same = np.unique(co.round(4), axis=0, return_inverse=True)      # vrcholy rozdelene kvuli hranam patri k sobe
    same = same.ravel()
    e = np.empty(len(m.edges) * 2, "i4")
    m.edges.foreach_get("vertices", e)
    e = same[e.reshape(-1, 2)]
    label = np.arange(same.max() + 1)
    while True:                                        # nejmensi cislo se siri po hranach pres cely kus
        low = np.minimum(label[e[:, 0]], label[e[:, 1]])
        new = label.copy()
        np.minimum.at(new, e[:, 0], low)
        np.minimum.at(new, e[:, 1], low)
        new = new[new]
        if (new == label).all():
            break
        label = new
    part = label[same]
    count = np.bincount(part, minlength=len(label)).clip(1)
    mean = np.stack([np.bincount(part, co[:, k], len(label)) for k in range(3)], 1) / count[:, None]
    d = co - mean[part]
    cov = np.stack([np.stack([np.bincount(part, d[:, i] * d[:, j], len(label)) for j in range(3)], 1) for i in range(3)], 1)
    main = np.linalg.eigh(cov)[1][:, :, 2]
    uv = m.uv_layers[0]
    uv.name = "UVMap"
    out = np.empty((len(m.loops), 2), "f")
    up = np.array([0, 0, 1.0])
    for p in m.polygons:
        i = np.array(p.vertices)
        q, n = co[i], np.array(p.normal)
        name, size = pick[p.material_index]
        side = np.roll(q, -1, 0) - q
        long = np.linalg.norm(side, axis=1)
        if name in ("hrad1", "hrad2"):
            a = up if abs(n[2]) < 0.9 else np.array([0, 1.0, 0])
        elif len(i) == 4 and long.max() > 1.5 * long.min():
            a = side[long.argmax()]
        else:
            a = np.eye(3)[np.abs(main[part[i[0]]]).argmax()]     # ramy a desky: podel nejblizsi osy domu
        a = a - n * a.dot(n)
        if np.linalg.norm(a) < 1e-6:
            a = np.cross(n, (1.0, 0.3, 0.1))
        a /= np.linalg.norm(a)
        shift = (part[i[0]] * np.array([0.618034, 0.754878])) % 1 if name not in ("hrad1", "hrad2") else 0
        out[p.loop_start:p.loop_start + p.loop_total] = np.stack([q @ np.cross(n, a), q @ a], 1) / size + shift
    uv.data.foreach_set("uv", out.ravel())
    for k, s in enumerate(o.material_slots):
        s.material = look(pick[k][0]) if pick[k] else s.material


def lerp(a, b, t):
    return a + (b - a) * t


def hrad():
    """Hrad podle Fusimi-Momojamy: velka vez o peti patrech, mala o trech, mezi nimi hradba s branou a vedle veze nizky dum.
    Stoji presne tam, kde drive sken, takze vysky zeme v hrad_zem.json plati dal; osa X soustavy A miri pryc od nadvori."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = Castle()
    c.at = Matrix.Translation((4.95, -16.97, 0)) @ Matrix.Rotation(math.atan2(13, 26), 4, "Z")

    # velka vez
    c.base(0, 0, (13.8, 13.2), (11.6, 11.0), 1.5, 12.0)
    floors = [((11.3, 10.7), 12.0, 15.8, (14.1, 13.5), 17.9), ((9.8, 9.2), 17.6, 20.9, (12.3, 11.7), 22.8), ((8.3, 7.7), 22.5, 25.7, (10.7, 10.1), 27.5), ((6.9, 6.3), 27.2, 30.3, (9.1, 8.5), 31.9)]
    for k, (half, low, high, eave, top) in enumerate(floors):
        upper = floors[k + 1][0] if k < 3 else (5.5, 4.9)
        c.storey(0, 0, half, low, high)
        c.skirt(0, 0, eave, high - 0.25, (upper[0] - 0.1, upper[1] - 0.1), top, wall=half)
    for k in (0, 2):
        c.dormer(k, 0, 0, (0, 0), 0, 5.6, 13.0, 8.0, 15.95, 20.3)
        c.dormer(k, 0, 0, (0, 0), 0, 3.6, 9.9, 6.0, 25.75, 28.6, bell=True)
    for k in (1, 3):
        for s in (-1, 1):
            c.dormer(k, 0, 0, (0, 0), s * 5.3, 3.5, 12.4, 8.0, 15.95, 18.9)
        c.dormer(k, 0, 0, (0, 0), 0, 4.8, 10.8, 6.5, 20.95, 24.7)
    c.storey(0, 0, (5.4, 4.8), 31.6, 36.0, boards=1.45)
    c.balcony(0, 0, (6.6, 6.0), 32.6)
    c.hall(0, 0, (7.9, 7.3), 35.8, 41.6, 5.0, wall=(5.4, 4.8), lift=0.7)
    for s in (-1, 1):
        c.fish(s * 5.2, 0, 41.75, 0 if s > 0 else math.pi)

    # mala vez, ma hreben napric k velke
    x, y = 12.3, 40.2
    c.base(x, y, (11.2, 8.9), (9.5, 7.2), -0.6, 9.0)
    c.storey(x, y, (9.2, 6.9), 9.0, 12.6)
    c.skirt(x, y, (11.7, 9.4), 12.35, (6.9, 4.9), 14.6, wall=(9.2, 6.9))
    c.storey(x, y, (7.0, 5.0), 14.3, 17.4)
    c.skirt(x, y, (9.1, 7.1), 17.15, (4.8, 3.7), 19.0, wall=(7.0, 5.0))
    c.storey(x, y, (4.9, 3.8), 18.7, 22.6, boards=1.45)
    c.balcony(x, y, (6.0, 4.9), 19.75)
    c.hall(x, y, (7.0, 5.9), 22.4, 26.7, 4.3, wall=(4.9, 3.8))
    for k in (1, 3):
        c.dormer(k, x, y, (0, 0), 0, 4.6, 8.5, 4.0, 12.5, 15.9)
    for k in (0, 2):
        c.dormer(k, x, y, (0, 0), 0, 3.2, 10.8, 6.0, 12.5, 15.0)
    for s in (-1, 1):
        c.fish(x + s * 4.5, y, 26.85, 0 if s > 0 else math.pi)

    # hradba mezi vezemi s branou do nadvori
    c.base(5.8, 22.3, (3.9, 13.6), (3.3, 13.0), 1.0, 8.3)
    c.storey(5.8, 22.3, (3.1, 12.8), 8.3, 11.4, boards=1.2, skip=((2, 6), (2, 7), (2, 5)))
    c.hall(5.8, 22.3, (13.6, 4.5), 11.2, 14.3, 13.2, turn=math.pi / 2, wall=(12.8, 3.1), lift=0.0)
    c.door(2, 5.8, 22.3, (3.1, 12.8), 0, 8.4, 2.4, 2.45)

    # nizky dum u velke veze
    c.base(-21.0, -0.8, (10.4, 6.3), (9.8, 5.7), 2.5, 9.9)
    c.storey(-21.0, -0.8, (9.6, 5.5), 9.9, 13.2)
    c.hall(-21.0, -0.8, (11.3, 7.2), 12.95, 17.2, 8.6, wall=(9.6, 5.5))

    return c.model()


def torii():
    load(f"{FAB}/Japanese Torii Gate-faa97d74/japanese_torii_gate.glb")
    o = merge(lambda o: True)
    settle(o, 6.0)
    o.data.uv_layers.new(name="Atlas")  # puvodni rozvinuti je dobre, textury se jen prepisou na jednu barvu a normalu
    a = np.empty(len(o.data.loops) * 2, "f")
    o.data.uv_layers["UVMap"].uv.foreach_get("vector", a)
    o.data.uv_layers["Atlas"].uv.foreach_set("vector", a)
    o.data.uv_layers.active = o.data.uv_layers["Atlas"]
    bake(o, None, 2048, shade=0.6)
    return o


def hostinec():
    load(INN)
    o = merge(lambda o: "Plane.0" not in o.name and max(o.dimensions) < 40)
    settle(o, 1.0, -90)
    for slot in o.material_slots:
        slot.material = slot.material or nodes("prazdny")[0]
    # za latkami v prizemi je papir, ne omitka
    paper = o.data.materials
    paper.append(nodes("papir_okna")[0])
    wall = [k for k, s in enumerate(o.material_slots) if s.material.name.startswith("Plaster")]
    for p in o.data.polygons:
        if p.material_index in wall and abs(p.normal.z) < 0.1 and p.center.z < 3.0:
            p.material_index = len(paper) - 1
    beam, plank = ("tram", 1.6), ("prkno", 1.6)
    looks = {"papir_okna": ("papir", 1.0), "Plaster": ("hrad1", 4.0), "Concrete Bare": ("kvadr", 2.5), "Blue roof bricks": ("keramika", 1.6), "Metal": ("zelezo", 1.0), "Wood 122.001": beam, "Wood Parquet": beam, "Wood.003": ("hrad2", 2.0)}
    return dress(o, {**looks, **{n: beam for n in ("Wood", "Wood 124", "Wood 122", "Wood.001", "Wood.002", "Wood.004", "Wood.006")}, "Wood.005": plank})


def dum():
    load(f"{FAB}/Japanese Village House-13a5fcfe/japanese_village_house.glb")
    o = merge(lambda o: True)
    settle(o, 1.25)
    return dress(o, dict(ceramic_roof_001=("keramika", 1.6), Material=("keramika", 1.6), fassade=("hrad1", 4.0), fassade_sheets=("papir", 1.0), grey=("kvadr", 2.5), wood_planks_dirt_001=("prkno", 1.6), wood=("tram", 1.6)))


def pagoda():
    """Petipatrova pagoda jako v Kjotu: kazde patro je mensi, pod strechami konzoly, na spicce zlaty sorin s deviti kruhy"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = Castle()
    c.DARK, c.RAFTER = c.RED, 0.36
    for z, half in ((-0.60, 4.5), (0.0, 4.3), (0.38, 4.1)):
        for k, o, b in c.sides(0, 0, half, half):
            n = round(2 * b / 1.25)
            for j in range(n):
                h = 0.60 if z < 0 else 0.38
                c.beam(c.BLOCK, o - 0.45, -b + (j + 0.5) * 2 * b / n, z + h / 2, 0.90, 2 * b / n - 0.015, h)
    c.swatch(c.BLOCK, [(-3.6, -3.6, 0.75), (3.6, -3.6, 0.75), (3.6, 3.6, 0.75), (-3.6, 3.6, 0.75)])
    for j in range(4):
        c.beam(c.BLOCK, 0, -4.10 - 0.36 * (4 - j), 0.19 * j, 2.6, 0.42, 0.19, True)
    # (pulka sirky zdi, okap, zed od, zed do, kam saha strecha)
    floors = [(3.05, 6.40, 0.76, 3.75, 6.35), (2.60, 5.85, 6.05, 7.95, 10.45), (2.30, 5.40, 10.15, 11.90, 14.25), (2.00, 4.95, 13.95, 15.60, 17.80), (1.75, 4.55, 17.50, 19.05, 22.3)]
    for k, (half, eave, low, high, top) in enumerate(floors):
        c.cell(0, 0, (half, half), low, high, (3, 3), 0.13 if k else 0.15, (0, 1, 2, 3), 0.55)
        inner = floors[k + 1][0] - 0.05 if k < 4 else 0.22
        c.skirt(0, 0, (eave, eave), high + 0.98, (inner, inner), top, 0.50, wall=(half, half))
        if k:
            c.beam(c.RED, 0, 0, low + 0.02, 2 * half + 1.0, 2 * half + 1.0, 0.12, True)
            c.rail(0, 0, (half + 0.42, half + 0.42), low + 0.06, height=0.62)
        for s in (-1, 1):                               # zvonky na rozich
            for t in (-1, 1):
                x, y, z = s * (eave - 0.22), t * (eave - 0.22), high + 1.10
                c.lathe(c.GOLD, x, y, [(0.012, z), (0.015, z - 0.16), (0.07, z - 0.20), (0.09, z - 0.40), (0.12, z - 0.47), (0, z - 0.45)], 10)
    z = 22.15
    c.beam(c.GOLD, 0, 0, z + 0.22, 0.92, 0.92, 0.50, True)
    c.lathe(c.GOLD, 0, 0, [(0.62, z + 0.46), (0.60, z + 0.52), (0.50, z + 0.80), (0.20, z + 0.98), (0.40, z + 1.10), (0.46, z + 1.22), (0.10, z + 1.26), (0.085, z + 6.1), (0, z + 6.9)], 18)
    for k in range(9):
        r, h = 0.62 - 0.036 * k, z + 1.62 + 0.42 * k
        c.lathe(c.GOLD, 0, 0, [(r, h - 0.05), (r + 0.045, h), (r, h + 0.05), (r - 0.09, h + 0.03), (r - 0.09, h - 0.03), (r, h - 0.05)], 20)
        for s in range(4):
            keep, c.at = c.at, c.at @ Matrix.Rotation(s * math.pi / 2, 4, "Z")
            c.beam(c.GOLD, r / 2, 0, h, r, 0.04, 0.04, True)
            c.at = keep
    for s in range(4):                                  # plamen nad kruhy
        keep, c.at = c.at, c.at @ Matrix.Rotation(s * math.pi / 2, 4, "Z")
        q = [(0.05, 0, z + 5.45), (0.42, 0, z + 5.60), (0.26, 0, z + 5.85), (0.36, 0, z + 6.10), (0.05, 0, z + 6.25)]
        c.swatch(c.GOLD, q)
        c.swatch(c.GOLD, q[::-1])
        c.at = keep
    for h, r in ((6.42, 0.15), (6.78, 0.19)):
        c.lathe(c.GOLD, 0, 0, [(0, z + h - r)] + [(r * math.sin(math.pi * j / 6), z + h - r * math.cos(math.pi * j / 6)) for j in range(1, 6)] + [(0, z + h + r * 1.25)], 14)
    return c.model()


def lucerna():
    load(PAGODA)
    o = merge(lambda o: o.name == "Stone_lantern_1")
    settle(o, 1.9)
    stone = plain("k", "Concrete Bare_BaseColor.jpg", 1.4, (0.62, 0.64, 0.60))
    for s in o.material_slots:
        s.material = stone
    unwrap(o, 0.004)
    bake(o, None, 1024)
    return o


def lampion():
    load(PAGODA)
    o = merge(lambda o: o.name in ("Lantern_pole_1.010", "Lantern_1.011"))
    for s in o.material_slots:
        if "paper" not in s.material.name:
            s.material = plain("w", "wood-diffuse_122.jpg", 0.8, (0.45, 0.33, 0.27))
        else:
            s.material, t, b = nodes("papir")
            b.inputs["Base Color"].default_value = (0.95, 0.80, 0.52, 1)
    settle(o, 1.7)
    unwrap(o, 0.004)
    bake(o, None, 1024, shade=0.6)
    return o


def metin():
    """Kamen Metin: cerne krystaly srostle u zeme, v trhlinach zhne cervena; tu material ve hre rozsviti podle barvy"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import random
    rnd = random.Random(5)
    shards = [(0, 0, 3.6, 0.72, 0.05, 0.3)]
    for k in range(8):
        a, h = k * 0.785 + rnd.uniform(-0.2, 0.2), rnd.uniform(0.9, 2.3)
        shards.append((0.55 * math.cos(a), 0.55 * math.sin(a), h, 0.42, rnd.uniform(0.25, 0.55), a))
    for x, y, h, r, lean, a in shards:
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=r * 0.55, depth=h * 0.8, location=(0, 0, h * 0.4 - 0.3))
        o = bpy.context.object
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r * 0.55, radius2=0.01, depth=h * 0.35, location=(0, 0, h * 0.975 - 0.3))
        for part in (o, bpy.context.object):
            part.data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(lean, 4, (-math.sin(a), math.cos(a), 0)) @ Matrix.Rotation(rnd.uniform(0, 1), 4, "Z") @ Matrix.Translation(part.location))
            part.location = (0, 0, 0)
    bpy.context.view_layer.update()
    high = merge(lambda o: True)
    for kind, size in (("REMESH", 0.03), ("CLOUDS", 0.35), ("VORONOI", 0.5)):
        if kind == "REMESH":
            m = high.modifiers.new(kind, kind)
            m.mode, m.voxel_size = "VOXEL", size
        else:
            t = bpy.data.textures.new(kind, kind)
            t.noise_scale = size
            m = high.modifiers.new(kind, "DISPLACE")
            m.texture, m.strength = t, 0.12
        only(high)
        bpy.ops.object.modifier_apply(modifier=m.name)
    m, t, b = nodes("obsidian")
    stone = blend(t, box_image(t, picture("Concrete Bare_BaseColor.jpg"), 1.1), (0.16, 0.15, 0.20), 1.0, "MULTIPLY")
    c = t.nodes.new("ShaderNodeTexCoord")
    warp = t.nodes.new("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 3.0
    t.links.new(c.outputs["Object"], warp.inputs["Vector"])
    add = t.nodes.new("ShaderNodeVectorMath")
    add.operation = "MULTIPLY_ADD"
    t.links.new(warp.outputs["Color"], add.inputs[0])
    add.inputs[1].default_value = (0.35, 0.35, 0.35)
    t.links.new(c.outputs["Object"], add.inputs[2])
    cells = t.nodes.new("ShaderNodeTexVoronoi")
    cells.feature = "DISTANCE_TO_EDGE"
    cells.inputs["Scale"].default_value = 1.7
    t.links.new(add.outputs[0], cells.inputs["Vector"])
    crack = t.nodes.new("ShaderNodeMapRange")
    crack.interpolation_type = "SMOOTHSTEP"
    t.links.new(cells.outputs["Distance"], crack.inputs[0])
    for i, v in enumerate((0.006, 0.03, 1.0, 0.0)):
        crack.inputs[1 + i].default_value = v
    t.links.new(blend(t, stone, (1.0, 0.035, 0.012), crack.outputs[0]), b.inputs["Base Color"])
    high.data.materials.clear()
    high.data.materials.append(m)
    low = simplify(high, 5000)
    unwrap(low, 0.004)
    bake(low, high, 1024, 0.05, 0.6)
    lo, _ = bounds(low)
    low.data.transform(Matrix.Translation((0, 0, -float(lo[2]) - 0.3)))
    return low


def color(name, c):
    m, t, b = nodes(name)
    b.inputs["Base Color"].default_value = (*c, 1)
    return m


def put(mat, turn=(0, 0, 0), smooth=False):
    o = bpy.context.object
    o.rotation_euler = [math.radians(a) for a in turn]
    o.data.materials.append(mat)
    if smooth:
        o.data.shade_smooth()
    return o


def box(x, y, z, sx, sy, sz, mat, turn=(0, 0, 0), bevel=0.012):
    """Stred a cele rozmery"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
    o = put(mat, turn)
    o.data.transform(Matrix.Diagonal((sx, sy, sz, 1)))
    if bevel:
        m = o.modifiers.new("hrana", "BEVEL")
        m.width, m.segments = bevel, 1
    return o


def rod(x, y, z, r, length, mat, turn=(0, 0, 0), n=10, top=None):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if top is None else top, depth=length, location=(x, y, z))
    return put(mat, turn, True)


def mesh(verts, faces, mat, uvs=None, smooth=False):
    m = bpy.data.meshes.new("tvar")
    m.from_pydata(verts, [], faces)
    if uvs:
        layer = m.uv_layers.new(name="UVMap")
        for l in m.loops:
            layer.data[l.index].uv = uvs[l.vertex_index]
    o = bpy.data.objects.new("tvar", m)
    bpy.context.scene.collection.objects.link(o)
    m.materials.append(mat)
    if smooth:
        m.shade_smooth()
    return o


def tiled_roof(X, Y, top, low, tiles, dark, rows=26):
    """Strecha s hrebenem podel X, polovicni rozmery X a Y: prohnuty spad, rady oblych tasek, hreben a stitova prkna"""
    def slope(t):
        return Y * t, top - (top - low) * (1.28 * t - 0.28 * t * t)
    steps = 9
    for s in (-1, 1):
        v, f = [], []
        for i in range(steps + 1):
            y, z = slope(i / steps)
            v += [(-X, s * y, z), (X, s * y, z), (-X, s * y, z - 0.07), (X, s * y, z - 0.07)]
        for i in range(steps):
            a, b = i * 4, i * 4 + 4
            f += [(a, a + 1, b + 1, b), (a + 2, b + 2, b + 3, a + 3), (a, b, b + 2, a + 2), (a + 1, a + 3, b + 3, b + 1)]
        f.append((steps * 4, steps * 4 + 1, steps * 4 + 3, steps * 4 + 2))
        mesh(v, f, tiles)
        for k in range(rows):
            x = -X + 0.06 + k * (2 * X - 0.12) / (rows - 1)
            v, f = [], []
            for i in range(steps):
                # kazda taska je dole o kousek vys, takze lezi pres dalsi
                for t, r, up in ((i / steps, 0.062, 0.0), ((i + 1) / steps + 0.012, 0.074, 0.028)):
                    y, z = slope(min(t, 1.02))
                    v += [(x + r * math.cos(a), s * y, z + up + r * 0.8 * math.sin(a)) for a in (j * math.pi / 5 for j in range(6))]
                a = i * 12
                f += [(a + j, a + j + 1, a + j + 7, a + j + 6) for j in range(5)]
                f.append(tuple(a + 6 + j for j in range(6)))
            mesh(v, f, tiles, smooth=False)
        for x in (-X, X):
            for i in range(steps):
                (y0, z0), (y1, z1) = slope(i / steps), slope((i + 1) / steps)
                box(x, s * (y0 + y1) / 2, (z0 + z1) / 2 - 0.08, 0.06, math.hypot(y1 - y0, z1 - z0) + 0.03, 0.2, dark, (s * math.degrees(math.atan2(z1 - z0, y1 - y0)), 0, 0), 0.008)
    box(0, 0, top + 0.09, 2 * X + 0.1, 0.24, 0.2, tiles)
    rod(0, 0, top + 0.22, 0.10, 2 * X + 0.24, tiles, (0, 90, 0), 12)
    for s in (-1, 1):
        rod(s * (X + 0.12), 0, top + 0.18, 0.19, 0.08, tiles, (0, 90, 0), 16)


def kovarna():
    """Otevrena kovarna: vyhen s kominem, mech, police s meci a pult s lektvary pod taskovou strechou. Predek k -Y, uhli zhne diky Glow v materialu ve hre."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import random
    rnd = random.Random(8)
    wood = plain("drevo", "wood-diffuse_122.jpg", 1.5, (0.62, 0.45, 0.34))
    dark = plain("tmave", "wood-diffuse_122.jpg", 1.2, (0.30, 0.21, 0.16))
    boards = plain("prkna", "wood-90_diffuse.jpg", 1.4, (0.66, 0.52, 0.40))
    stone = plain("kamen", "Concrete Bare_BaseColor.jpg", 1.6, (0.50, 0.49, 0.46))
    clay = plain("hlina", "Plaster_basecolor.jpg", 1.8, (0.66, 0.50, 0.36))
    tiles = plain("tasky", "Concrete Bare_BaseColor.jpg", 1.7, (0.27, 0.30, 0.35))
    iron = plain("zelezo", "Concrete Bare_BaseColor.jpg", 0.8, (0.16, 0.16, 0.18))
    steel = plain("ocel", "Concrete Bare_BaseColor.jpg", 0.9, (0.95, 0.98, 1.0), 0.6)

    def picture_of(name):
        m, t, b = nodes(name)
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(f"{OUT}/Panel/nahled_{name}.png")
        t.links.new(n.outputs[0], b.inputs["Base Color"])
        return m

    red, blue, gold, coal, grip, water = color("cervena", (0.26, 0.012, 0.010)), color("modra", (0.01, 0.05, 0.5)), color("zlato", (0.62, 0.38, 0.10)), color("uhli", (0.012, 0.011, 0.012)), color("rukojet", (0.03, 0.02, 0.05)), color("voda", (0.02, 0.04, 0.045))
    curtain, sign = picture_of("zaves"), picture_of("cedule")

    def katana(x, y, z, turn, scabbard=None):
        """Mec podel osy X: prohnuta cepel, zlata zastita, omotana rukojet"""
        v, f, n = [], [], 14
        for i in range(n + 1):
            t = i / n
            bend, w = 0.075 * (t - 0.5) ** 2 * 4 - 0.02, 0.017 * (1 if t < 0.93 else (1 - t) / 0.07 + 0.05)
            v += [(t * 0.74, 0, bend + w), (t * 0.74, 0.006, bend), (t * 0.74, 0, bend - w), (t * 0.74, -0.006, bend)]
        for i in range(n):
            f += [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for k in range(4)]
        blade = mesh(v, f, scabbard or steel)
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.042, depth=0.01, location=(-0.005, 0, 0.055))
        guard = put(gold, (0, 90, 0))
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.017, depth=0.25, location=(-0.135, 0, 0.062))
        handle = put(grip, (0, 88, 0), True)
        bpy.context.view_layer.update()
        spot = Matrix.Translation((x, y, z)) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4()
        for o in (blade, guard, handle):
            o.matrix_world = spot @ o.matrix_world

    W, D, H = 2.5, 1.7, 2.45                    # polovina sirky a hloubky, vyska sloupu
    # kamenna podlaha z desek
    for i in range(6):
        for k in range(4):
            box(-2.5 + i * 1.0 + rnd.uniform(-0.01, 0.01), -1.65 + k * 1.1, 0.02 + rnd.uniform(-0.012, 0.012), 0.975, 1.075, 0.2, stone, (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0), 0.02)
    for x in (-W, 0, W):
        for y in ((-D, D) if x else (D,)):
            box(x, y, 0.17, 0.32, 0.32, 0.16, stone, bevel=0.03)
            box(x, y, H / 2 + 0.2, 0.17, 0.17, H, dark)
    for y in (-D, D):
        box(0, y, H + 0.30, 2 * W + 0.8, 0.15, 0.22, dark)
        box(0, y, H - 0.12, 2 * W, 0.09, 0.12, dark)
    for x in (-W, 0, W):
        box(x, 0, H + 0.43, 0.15, 2 * D + 0.1, 0.18, dark)
        box(x, 0, H + 1.02, 0.13, 0.13, 1.0, dark)
        for s in (-1, 1) if x else ():
            box(x, s * 0.75, H + 0.74, 0.09, 1.70, 0.11, dark, (-s * 33, 0, 0))
    for s in (-1, 1):
        box(-W + 0.35, -D, H - 0.10, 0.08, 0.08, 0.75, dark, (0, 45, 0))
        box(W - 0.35, -D, H - 0.10, 0.08, 0.08, 0.75, dark, (0, -45, 0))
    # zadni stena a pulka bocnich z prken, nahore volno na kour
    x = -W + 0.16
    while x < W - 0.1:
        w = rnd.uniform(0.17, 0.25)
        box(x + w / 2, D, 1.27 + rnd.uniform(-0.02, 0.02), w - 0.012, 0.035, 2.15, boards, (0, rnd.uniform(-0.3, 0.3), 0), 0.006)
        x += w
    for s in (-1, 1):
        y = -0.35
        while y < D - 0.1:
            w = rnd.uniform(0.17, 0.25)
            box(s * W, y + w / 2, 0.80 + rnd.uniform(-0.02, 0.02), 0.035, w - 0.012, 1.25, boards, bevel=0.006)
            y += w
        box(s * W, 0.65, 1.46, 0.09, 2.1, 0.08, dark)
        box(s * W, -0.38, 0.85, 0.12, 0.12, 1.3, dark)

    top = H + 1.62
    tiled_roof(W + 0.55, D + 0.75, top, H + 0.32, tiles, dark)
    # stit nad bocni stranou
    for s in (-1, 1):
        mesh([(s * W, -1.75, H + 0.5), (s * W, 1.75, H + 0.5), (s * W, 0, top - 0.12)], [(0, 1, 2) if s > 0 else (2, 1, 0)], clay)

    # vyhen: kamenny kvadr, v nem zhave uhli, nad nim hlineny lapac koure s kominem
    fx, fy = 1.45, 0.98
    for z, w in ((0.27, 0), (0.50, 0.04), (0.73, 0)):
        for i in range(4):
            for y, face_y in ((fy - 0.52, 0), (fy + 0.52, 0)):
                box(fx - 0.60 + i * 0.40 + w, y, z, 0.385, 0.20, 0.215, stone, (0, 0, rnd.uniform(-1, 1)), 0.02)
        for k in range(3):
            for x in (-0.72, 0.72):
                box(fx + x, fy - 0.30 + k * 0.30, z, 0.20, 0.29, 0.215, stone, (0, 0, rnd.uniform(-1, 1)), 0.02)
    box(fx, fy, 0.42, 1.3, 0.95, 0.5, coal, bevel=0)
    for k in range(90):
        a, r = rnd.uniform(0, 6.28), rnd.uniform(0, 1) ** 0.7
        hot = r < rnd.uniform(0.45, 0.85)
        x, y = r * 0.58 * math.cos(a), r * 0.38 * math.sin(a)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.045, 0.075), location=(fx + x, fy + y, 0.70 + 0.12 * (1 - r * r)))
        put(color("zar", (rnd.uniform(0.75, 1.0), rnd.uniform(0.05, 0.16), 0.012)) if hot and "zar" not in bpy.data.materials else bpy.data.materials["zar"] if hot else coal, (rnd.uniform(0, 90), rnd.uniform(0, 90), 0))
    v = []
    for sx, sy, z in ((0.80, 0.58, 1.55), (0.80, 0.58, 1.68), (0.27, 0.27, 2.35), (0.24, 0.24, top + 0.75)):
        v += [(fx + a * sx, fy + 0.10 + b * sy, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mesh(v, [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(3) for k in range(4)] + [(3, 2, 1, 0)], clay)
    box(fx, fy + 0.10, top + 0.78, 0.64, 0.64, 0.10, stone)
    box(fx, fy + 0.10, top + 0.84, 0.36, 0.36, 0.02, coal, bevel=0)
    for x in (-0.74, 0.74):
        box(fx + x, fy - 0.42, 1.18, 0.09, 0.09, 0.72, iron)
    # kus zeleza v uhli, klest a mech vedle
    box(fx - 0.45, fy - 0.42, 0.90, 0.045, 0.72, 0.02, iron, (14, 0, 12), 0)
    box(0.18, 1.12, 0.50, 0.95, 0.46, 0.55, wood)
    box(0.18, 1.12, 0.80, 1.02, 0.52, 0.05, dark)
    rod(-0.52, 1.12, 0.52, 0.022, 0.55, dark, (0, 90, 0))
    rod(-0.80, 1.12, 0.52, 0.025, 0.26, dark, (90, 0, 0))
    rod(0.70, 1.10, 0.62, 0.05, 0.26, iron, (0, 90, 0))

    # stena s meci: tri na drzacich, pod nimi naradi
    for i, z in enumerate((2.12, 1.86, 1.60)):
        for x in (-2.05, -1.45):
            box(x, D - 0.10, z - 0.03, 0.05, 0.16, 0.05, dark)
        katana(-2.05, D - 0.15, z, (0, 0, 0), (None, red, None)[i] if i != 1 else color("pochva", (0.10, 0.01, 0.012)))
    box(-1.72, D - 0.05, 1.34, 1.35, 0.06, 0.07, dark)
    for k, x in enumerate((-2.2, -1.95, -1.7, -1.45, -1.2)):
        rod(x, D - 0.10, 1.13, 0.014, 0.42, wood if k % 2 else iron, (0, 0, 0), 7)
        if k % 2:
            box(x, D - 0.10, 0.93, 0.15, 0.06, 0.06, iron)
        else:
            rod(x + 0.045, D - 0.10, 1.13, 0.012, 0.42, iron, (0, 6, 0), 7)

    # kad s vodou a sud s hotovymi meci
    for x, y, r, h, fill in ((-0.62, 0.72, 0.30, 0.55, water), (-2.12, 0.85, 0.25, 0.62, coal)):
        rod(x, y, 0.12 + h / 2, r * 0.88, h, boards, n=16, top=r)
        rod(x, y, 0.12 + h + 0.002, r * 0.88, 0.02, fill, n=16)
        for q in (0.22, 0.78):
            rod(x, y, 0.12 + h * q, r * (0.90 + 0.12 * q), 0.05, iron, n=16)
    for k in range(4):
        a = k * 1.6 + 0.4
        katana(-2.12 + 0.10 * math.cos(a), 0.85 + 0.10 * math.sin(a), 0.98, (0, 84 + 5 * math.sin(a), math.degrees(a)))

    # pult obchudku vlevo vpredu: platno, mec na stojanku, lektvary
    box(-1.42, -1.18, 0.84, 1.75, 0.62, 0.06, wood)
    for x in (-2.2, -0.64):
        for y in (-1.40, -0.96):
            box(x, y, 0.46, 0.08, 0.08, 0.70, dark)
    box(-1.42, -1.18, 0.875, 1.05, 0.64, 0.012, color("platno", (0.13, 0.012, 0.014)), bevel=0)
    mesh([(-1.945, -1.502, 0.88), (-0.895, -1.502, 0.88), (-0.895, -1.506, 0.52), (-1.945, -1.506, 0.52)], [(3, 2, 1, 0)], bpy.data.materials["platno"])
    for x in (-1.72, -1.22):
        box(x, -1.10, 0.95, 0.04, 0.22, 0.14, dark)
    katana(-1.80, -1.16, 1.03, (0, 0, 0))
    katana(-1.80, -1.04, 1.03, (0, 0, 0), bpy.data.materials["pochva"])
    for k in range(6):
        x, y, m = -0.78 + (k % 2) * 0.12, -1.36 + (k // 2) * 0.17, red if k % 2 else blue
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=7, radius=0.045, location=(x, y, 0.915))
        put(m, smooth=True)
        rod(x, y, 0.965, 0.014, 0.05, m, n=8)
        rod(x, y, 0.995, 0.016, 0.02, wood, n=8)
    for k, (x, y) in enumerate(((-2.18, -1.30), (-2.10, -1.08))):
        rod(x, y, 0.90, 0.10, 0.06, iron, n=16)
        rod(x, y, 0.955, 0.095, 0.06, (gold, iron)[k], n=16, top=0.03)

    # pytle s uhlim a poleny drivi u boku
    for x, y, r in ((2.12, -0.05, 0.24), (1.98, -0.42, 0.20)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=9, radius=1, location=(x, y, 0.12 + r * 0.95))
        put(clay, smooth=True).scale = (r, r * 0.9, r * 1.15)
        rod(x, y, 0.12 + r * 2.1, 0.05, 0.10, clay, n=8, top=0.09)
    for k in range(9):
        row = 0 if k < 4 else 1 if k < 7 else 2
        rod(W + 0.32, 0.1 + 0.19 * (k - (0, 4, 7)[row]) + 0.095 * row, 0.10 + 0.165 * row, 0.088, 0.55, wood, (0, 90, 0), 9)

    # zaves ve ctyrech pruzich pres levou polovinu vchodu, cedule a lampiony
    bar = H - 0.24
    rod(-1.25, -D - 0.02, bar, 0.022, 2.35, dark, (0, 90, 0), 8)
    for k in range(4):
        v, uv, f = [], [], []
        for j in range(7):
            for i in range(7):
                u, t = i / 6, j / 6
                x = -2.38 + 0.565 * k + 0.55 * u
                v.append((x, -D - 0.05 - 0.035 * t * math.sin(u * 6.3 + k * 1.7), bar + 0.01 - 0.62 * t + 0.02 * t * math.sin(u * 3.1)))
                uv.append(((k + u) / 4, 1 - t))
        for j in range(6):
            for i in range(6):
                a = j * 7 + i
                f.append((a, a + 7, a + 8, a + 1))
        o = mesh(v, f, curtain, uv, True)
        thick = o.modifiers.new("tloustka", "SOLIDIFY")
        thick.thickness = 0.008
    box(W + 0.02, -D - 0.13, 1.52, 0.36, 0.04, 1.08, dark)
    mesh([(W - 0.13, -D - 0.153, 1.02), (W + 0.17, -D - 0.153, 1.02), (W + 0.17, -D - 0.153, 2.02), (W - 0.13, -D - 0.153, 2.02)], [(0, 1, 2, 3)], sign, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for x in (0.35, 1.75):
        rod(x, -D - 0.45, H + 0.18, 0.006, 0.26, iron, n=5)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=11, radius=1, location=(x, -D - 0.45, H - 0.13))
        put(color("lampion", (0.85, 0.05, 0.02)) if "lampion" not in bpy.data.materials else bpy.data.materials["lampion"], smooth=True).scale = (0.15, 0.15, 0.20)
        for z in (-0.33, 0.07):
            rod(x, -D - 0.45, H + z, 0.075, 0.04, coal, n=12)

    bpy.context.view_layer.update()
    return dress(merge(lambda o: True), dict(drevo=("prkno", 1.6), tmave=("tram", 1.6), prkna=("prkno", 1.6), kamen=("dlazba", 2.5), hlina=("hlina", 4.0), tasky=("keramika", 1.6), zelezo=("zelezo", 1.0)))


def sypka():
    """Hradni sypka: kamenna podezdivka, bile zdi, dole prkna, tezke dvere a taskova strecha. Predek k -Y; v hradu zakryva misto, kde je sken potrhany."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import random
    rnd = random.Random(8)
    dark = plain("tmave", "wood-diffuse_122.jpg", 1.2, (0.30, 0.21, 0.16))
    boards = plain("prkna", "wood-90_diffuse.jpg", 1.4, (0.34, 0.27, 0.22))
    stone = plain("kamen", "Concrete Bare_BaseColor.jpg", 1.6, (0.62, 0.55, 0.42))
    plaster = plain("omitka", "Plaster_basecolor.jpg", 2.5, (0.90, 0.87, 0.78))
    tiles = plain("tasky", "Concrete Bare_BaseColor.jpg", 1.7, (0.30, 0.32, 0.36))
    iron = plain("zelezo", "Concrete Bare_BaseColor.jpg", 0.8, (0.14, 0.14, 0.15))
    W, D, H = 3.1, 2.6, 4.2
    # podezdivka z kvadru sahajici hluboko pod zem, stoji ve svahu
    box(0, 0, -0.9, 2 * W + 0.1, 2 * D + 0.1, 2.9, stone)
    for z in (-1.9, -1.45, -1.0, -0.55, -0.1, 0.35):
        for s in (-1, 1):
            for half, deep, along in ((W, D, True), (D, W, False)):
                x = -half - 0.1
                while x < half - 0.05:
                    w = min(rnd.uniform(0.5, 0.95), half + 0.12 - x)
                    at, off = x + w / 2, s * (deep + 0.06)
                    box(at if along else off, off if along else at, z + 0.02, w - 0.03 if along else 0.22, 0.22 if along else w - 0.03, 0.42, stone, bevel=0.03)
                    x += w
    box(0, 0, (0.55 + H) / 2, 2 * W, 2 * D, H - 0.55, plaster)
    # prkenny pas dole, sloupky a tramy
    for s in (-1, 1):
        for half, deep, along in ((W, D, True), (D, W, False)):
            x = -half
            while x < half - 0.02:
                w = min(rnd.uniform(0.2, 0.3), half - x)
                at, off = x + w / 2, s * (deep + 0.025)
                box(at if along else off, off if along else at, 1.15 + rnd.uniform(-0.02, 0.02), w - 0.012 if along else 0.05, 0.05 if along else w - 0.012, 1.2, boards, bevel=0.006)
                x += w
            for z, t in ((0.60, 0.12), (1.78, 0.10), (H - 0.12, 0.20)):
                box(0 if along else s * (deep + 0.04), s * (deep + 0.04) if along else 0, z, 2 * half + 0.16 if along else 0.10, 0.10 if along else 2 * half + 0.16, t, dark)
        for y in (-1, 1):
            box(s * W, y * D, (0.55 + H) / 2, 0.20, 0.20, H - 0.5, dark)
    # dvere se zeleznym kovanim, schod a dve mrizovana okna
    box(0, -D - 0.05, 1.72, 2.3, 0.16, 2.46, dark)
    for s in (-1, 1):
        box(s * 0.51, -D - 0.13, 1.66, 0.98, 0.09, 2.2, boards)
        for z in (0.85, 1.66, 2.45):
            box(s * 0.56, -D - 0.185, z, 0.84, 0.025, 0.09, iron)
            for k in range(4):
                rod(s * (0.24 + k * 0.21), -D - 0.20, z, 0.026, 0.03, iron, (90, 0, 0), 8)
        box(s * 2.05, -D - 0.03, 2.95, 0.86, 0.12, 0.72, dark)
        for k in range(5):
            box(s * 2.05 - 0.28 + k * 0.14, -D - 0.10, 2.95, 0.05, 0.05, 0.62, boards)
    box(0, -D - 0.22, 1.66, 0.34, 0.06, 0.12, iron)
    for i in range(6):
        box(0, -D - 0.40 - i * 0.16, (0.28 - i * 0.29 - 2.3) / 2, 2.3, 0.70 + i * 0.32, 0.28 - i * 0.29 + 2.3, stone, bevel=0.03)
    # strecha a stity
    top = H + 1.95
    tiled_roof(W + 0.65, D + 0.8, top, H + 0.10, tiles, dark, 30)
    for s in (-1, 1):
        mesh([(s * W, -D, H - 0.05), (s * W, D, H - 0.05), (s * W, 0, top - 0.12)], [(0, 1, 2) if s > 0 else (2, 1, 0)], plaster)
        for y in (-1.5, 0, 1.5):
            box(s * (W + 0.3), y, H + 0.12 + (1.5 - abs(y)) * 0.85, 0.7, 0.13, 0.13, dark)
    bpy.context.view_layer.update()
    o = merge(lambda o: True)
    unwrap(o)
    bake(o, None, 2048)
    return o


def flag(name):
    """Japonske znaky pod sebou jako tenke modely, z pisma Windows"""
    font = bpy.data.fonts.load("C:/Windows/Fonts/YuGothB.ttc", check_existing=True)
    out = []
    for i, sign in enumerate(name):
        bpy.ops.object.text_add(location=(0, 0, -0.42 * i), rotation=(math.radians(90), 0, 0))
        o = bpy.context.object
        o.data.body, o.data.font, o.data.size, o.data.align_x, o.data.align_y, o.data.extrude, o.data.resolution_u = sign, font, 0.40, "CENTER", "CENTER", 0.0, 1
        bpy.ops.object.convert(target="MESH")
        out.append(bpy.context.object)
    return out


def doplnky():
    """Drobnosti do vesnice v jedne texture: bambusovy plot, soudky sake, bedny a pytle, stanek, praporek, studna a lavicka se slunecnikem. Predek k -Y, kazdy kus je vlastni model."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import random
    rnd = random.Random(4)
    wood = plain("drevo", "wood-diffuse_122.jpg", 1.5, (0.62, 0.45, 0.34))
    dark = plain("tmave", "wood-diffuse_122.jpg", 1.2, (0.30, 0.21, 0.16))
    boards = plain("prkna", "wood-90_diffuse.jpg", 1.4, (0.66, 0.52, 0.40))
    bamboo = plain("bambus", "Plaster_basecolor.jpg", 0.4, (0.60, 0.47, 0.17))
    stone = plain("kamen", "Concrete Bare_BaseColor.jpg", 1.2, (0.42, 0.42, 0.40))
    straw = plain("slama", "Plaster_basecolor.jpg", 0.3, (0.72, 0.56, 0.27))
    sack = plain("pytel", "Plaster_basecolor.jpg", 0.9, (0.55, 0.42, 0.27))
    tiles = plain("tasky", "Concrete Bare_BaseColor.jpg", 1.7, (0.27, 0.30, 0.35))
    red, cream, rope, ink, green, orange, purple = (color(n, c) for n, c in dict(cervena=(0.42, 0.018, 0.012), rezna=(0.66, 0.55, 0.33), provaz=(0.10, 0.07, 0.04), inkoust=(0.02, 0.018, 0.02), zelen=(0.10, 0.24, 0.05), pomeranc=(0.72, 0.22, 0.03), lilek=(0.10, 0.02, 0.12)).items())
    done, shift = set(), 0.0

    def piece(name):
        """Vsechno, co pribylo od minula, je jeden kus; odlozi se stranou, aby se pri peceni navzajem nestinily"""
        nonlocal shift
        bpy.context.view_layer.update()
        shift += 6.0
        for o in [o for o in bpy.context.scene.objects if o.name not in done]:
            o.matrix_world = Matrix.Translation((shift, 0, 0)) @ o.matrix_world
            done.add(o.name)

    # bambusovy plot, dilec 2 m
    for x in (-1.0, 0.0):
        rod(x, 0, 0.50, 0.045, 1.05, dark, n=9)
    for k in range(9):
        rod(-0.89 + k * 0.222 + rnd.uniform(-0.01, 0.01), (-0.035, 0.035)[k % 2], 0.46 + rnd.uniform(-0.02, 0.02), 0.021, 0.92, bamboo, (0, rnd.uniform(-1.5, 1.5), 0), 7)
    for z in (0.22, 0.52, 0.80):
        rod(0, 0, z, 0.020, 2.04, bamboo, (0, 90, 0), 7)
        for k in range(9):
            box(-0.89 + k * 0.222, (-0.022, 0.022)[k % 2], z, 0.030, 0.075, 0.052, rope, (0, 45, 0), 0)
    piece("plot")

    # soudky sake ovazane slamou, tri dole a dva nahore, na cele rudy kruh se znakem
    for k, (x, z) in enumerate(((-0.62, 0.42), (0, 0.42), (0.62, 0.42), (-0.31, 0.96), (0.31, 0.96))):
        rod(x, 0, z, 0.285, 0.56, straw, (90, 0, 0), 18)
        for y in (-0.24, 0.0, 0.24):
            rod(x, y, z, 0.295, 0.030, rope, (90, 0, 0), 18)
        rod(x, -0.283, z, 0.215, 0.012, cream, (90, 0, 0), 18)
        rod(x, -0.292, z, 0.150, 0.010, red, (90, 0, 0), 18)
        for o in flag("酒米福酒寿"[k]):
            o.location, o.scale = (x, -0.300, z), (0.5, 0.5, 0.5)
            o.data.materials.append(cream)
    for y in (-0.2, 0.2):
        box(0, y, 0.07, 2.0, 0.10, 0.14, dark)
    piece("soudky")

    # bedny a pytle s ryzi
    for x, y, z, s, a in ((-0.38, 0.05, 0.26, 0.52, 6), (0.24, 0.10, 0.23, 0.46, -11), (-0.12, 0.08, 0.73, 0.42, 21)):
        box(x, y, z, s * 0.94, s * 0.94, s * 0.94, boards, (0, 0, a), 0.008)
        for u in (-1, 1):
            for w in (-1, 1):
                c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
                dx, dy = u * s * 0.46, w * s * 0.46
                box(x + dx * c - dy * n, y + dx * n + dy * c, z, 0.055, 0.055, s, dark, (0, 0, a), 0.006)
    for x, y, r in ((0.72, -0.12, 0.25), (0.45, -0.42, 0.22), (-0.72, -0.30, 0.23)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=9, radius=1, location=(x, y, r * 0.95))
        put(sack, smooth=True).scale = (r, r * 0.9, r * 1.15)
        rod(x, y, r * 2.1, 0.05, 0.10, sack, n=8, top=0.09)
    piece("bedny")

    # trzni stanek: pruhovana plachta, pult s kosiky ovoce a keramikou
    for x in (-1.2, 1.2):
        for y, h in ((-0.75, 2.05), (0.75, 2.45)):
            box(x, y, h / 2, 0.09, 0.09, h, dark)
    for y, h in ((-0.75, 2.05), (0.75, 2.45)):
        box(0, y, h, 2.7, 0.08, 0.08, dark)
    for k in range(10):
        v, f = [], []
        for j in range(9):
            t = j / 8
            sag = -0.09 * math.sin(t * math.pi) if t < 0.86 else -0.17 * (t - 0.86) / 0.14
            v += [(-1.45 + 0.29 * (k + i), 0.98 - 2.05 * min(t, 0.86) / 0.86 - 0.02 * (t > 0.86), 2.56 - 0.47 * min(t, 0.86) / 0.86 + sag + 0.015 * math.sin((k + i) * 1.9 + j)) for i in (0, 1)]
        f = [(j * 2, j * 2 + 2, j * 2 + 3, j * 2 + 1) for j in range(8)]
        o = mesh(v, f, cream if k % 2 else red, smooth=True)
        o.modifiers.new("tloustka", "SOLIDIFY").thickness = 0.012
    box(0, -0.42, 0.80, 2.45, 0.80, 0.06, boards)
    box(0, -0.80, 0.42, 2.40, 0.04, 0.72, dark)
    for x in (-1.12, 1.12):
        box(x, -0.42, 0.40, 0.07, 0.70, 0.78, dark)
    box(0, 0.45, 1.05, 2.3, 0.35, 0.05, boards)
    for i, fruit in enumerate((orange, green, purple, red)):
        x = -0.90 + i * 0.52
        rod(x, -0.45, 0.89, 0.17, 0.13, straw, n=14, top=0.225)
        for k in range(16):
            a, r = k * 2.4, 0.052 * math.sqrt(k)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.058, location=(x + r * math.cos(a), -0.45 + r * math.sin(a), 0.985 - 0.4 * r))
            put(fruit, smooth=True).scale = (1, 1, 1.0 if fruit != purple else 1.3)
    for k in range(6):
        x, h = -0.95 + k * 0.37, rnd.uniform(0.18, 0.30)
        rod(x, 0.45, 1.075 + h * 0.35, 0.05, h * 0.7, (stone, red, dark)[k % 3], n=12, top=0.10)
        rod(x, 0.45, 1.075 + h * 0.85, 0.10, h * 0.3, (stone, red, dark)[k % 3], n=12, top=0.045)
    piece("stanek")

    # praporek na bambusove tyci
    rod(0, 0, 1.9, 0.026, 3.8, bamboo, n=8)
    rod(0.30, 0, 3.62, 0.013, 0.66, bamboo, (0, 90, 0), 6)
    v = [(0.05 + 0.54 * i / 4, 0.03 * math.sin(i * 1.3 + j * 0.8) * (0.3 + j / 10), 3.60 - 2.35 * j / 10) for j in range(11) for i in range(5)]
    mesh(v, [(j * 5 + i, j * 5 + i + 5, j * 5 + i + 6, j * 5 + i + 1) for j in range(10) for i in range(4)], red, smooth=True).modifiers.new("tloustka", "SOLIDIFY").thickness = 0.008
    for side in (-1, 1):
        for i, o in enumerate(flag("夜夢羅")):
            o.location, o.rotation_euler = (0.32, side * 0.048, 3.10 - 0.62 * i), (math.radians(90) if side < 0 else math.radians(90), 0, 0 if side < 0 else math.pi)
            o.scale = (1.25, 1.25, 1.25)
            o.data.materials.append(cream)
    piece("praporek")

    # studna s vedrem pod striskou
    for row in range(3):
        for k in range(12):
            a = (k + 0.5 * (row % 2)) * math.pi / 6
            box(0.62 * math.cos(a), 0.62 * math.sin(a), 0.13 + row * 0.25, 0.24, 0.335, 0.24, stone, (0, 0, math.degrees(a) + rnd.uniform(-2, 2)), 0.03)
    rod(0, 0, 0.42, 0.55, 0.02, ink, n=18)
    for x in (-0.80, 0.80):
        box(x, 0, 1.12, 0.11, 0.11, 2.25, dark)
    box(0, 0, 2.18, 2.0, 0.10, 0.10, dark)
    rod(0, 0, 1.72, 0.085, 1.5, wood, (0, 90, 0), 10)
    for s in (-1, 1):
        box(0, s * 0.38, 2.36, 2.25, 0.92, 0.05, boards, (-s * 28, 0, 0))
        for k in range(9):
            rod(-1.04 + k * 0.26, s * 0.38, 2.40, 0.045, 0.92, tiles, (90 - s * 28, 0, 0), 7)
    rod(0, 0, 2.62, 0.075, 2.35, tiles, (0, 90, 0), 9)
    rod(0.12, 0, 1.36, 0.012, 0.62, rope, n=6)
    rod(0.12, 0, 0.96, 0.115, 0.24, boards, n=14, top=0.145)
    for z in (0.89, 1.03):
        rod(0.12, 0, z, 0.142, 0.022, dark, n=14)
    piece("studna")

    # lavicka s rudym platnem a papirovy slunecnik
    box(0, 0, 0.42, 1.80, 0.62, 0.05, wood)
    box(0, 0, 0.452, 1.55, 0.66, 0.014, red, bevel=0)
    for y in (-0.331, 0.331):
        box(0, y, 0.36, 1.55, 0.010, 0.18, red, bevel=0)
    for x in (-0.75, 0.75):
        for y in (-0.22, 0.22):
            box(x, y, 0.20, 0.07, 0.07, 0.40, dark)
    rod(0.98, 0.42, 1.25, 0.026, 2.5, dark, n=8)
    box(0.98, 0.42, 0.10, 0.36, 0.36, 0.20, stone, bevel=0.03)
    n, v = 24, [(0.98, 0.42, 2.62)]
    for r, z in ((0.45, 2.52), (0.90, 2.36), (1.32, 2.12)):
        v += [(0.98 + r * math.cos(k * 2 * math.pi / n), 0.42 + r * math.sin(k * 2 * math.pi / n), z - 0.025 * (k % 2) * r) for k in range(n)]
    f = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)] + [(1 + j * n + k, 1 + (j + 1) * n + k, 1 + (j + 1) * n + (k + 1) % n, 1 + j * n + (k + 1) % n) for j in range(2) for k in range(n)]
    o = mesh(v, f, red)
    o.data.materials.append(cream)
    for p in o.data.polygons:
        p.material_index = int(n <= p.index < 2 * n)      # svetly prstenec
    o.modifiers.new("tloustka", "SOLIDIFY").thickness = 0.012
    for k in range(0, n, 2):
        a = k * 2 * math.pi / n
        rod(0.98 + 0.45 * math.cos(a), 0.42 + 0.45 * math.sin(a), 2.40, 0.007, 0.92, bamboo, (0, 109, math.degrees(a)), 4)
    rod(0.98, 0.42, 2.66, 0.05, 0.10, dark, n=8, top=0.02)
    for x in (-0.45, -0.15):
        rod(x, 0.02, 0.49, 0.030, 0.06, stone, n=10, top=0.042)
    piece("lavicka")

    bpy.context.view_layer.update()
    o = merge(lambda o: True)
    unwrap(o, 0.0008)
    log("trojuhelniku", triangles(o))
    bake(o, None, 2048 if sys.argv[-1] == "rychle" else 4096)
    return o


def girlanda():
    """Rada papirovych lampionu na provaze mezi dvema sloupky, 7 m pres cestu; papir ve hre sviti (Lamp)"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dark, paper, red, cap = plain("tmave", "wood-diffuse_122.jpg", 1.2, (0.30, 0.21, 0.16)), color("papir", (0.86, 0.72, 0.50)), color("cervena", (0.42, 0.018, 0.012)), color("vicko", (0.03, 0.02, 0.02))
    for x in (-3.5, 3.5):
        rod(x, 0, 1.75, 0.065, 3.5, dark, n=10, top=0.05)
        box(x, 0, 0.06, 0.26, 0.26, 0.14, dark)
        box(x, 0, 3.42, 0.34, 0.07, 0.07, dark)
    rope = lambda x: 2.72 + 0.62 * (x / 3.5) ** 2
    for k in range(14):
        a, b = -3.5 + k * 0.5, -3.0 + k * 0.5
        rod((a + b) / 2, 0, (rope(a) + rope(b)) / 2, 0.010, math.hypot(b - a, rope(b) - rope(a)) + 0.01, cap, (0, 90 - math.degrees(math.atan2(rope(b) - rope(a), b - a)), 0), 5)
    for k in range(7):
        x = -2.7 + k * 0.9
        z = rope(x) - 0.30
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=11, radius=1, location=(x, 0, z))
        put(red if k % 2 else paper, smooth=True).scale = (0.155, 0.155, 0.205)
        for d in (-0.195, 0.195):
            rod(x, 0, z + d, 0.075, 0.045, cap, n=12)
        rod(x, 0, z - 0.29, 0.014, 0.16, red, n=5)
    bpy.context.view_layer.update()
    o = merge(lambda o: True)
    unwrap(o, 0.002)
    bake(o, None, 1024)
    return o


def vybava():
    """Vybaveni hradu, chramu, taboru a cest v jedne texture. Predek k -Y, kazdy kus je vlastni model, poradi viz PIECES."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import random
    rnd = random.Random(8)
    wood = plain("drevo", "wood-diffuse_122.jpg", 1.5, (0.62, 0.45, 0.34))
    dark = plain("tmave", "wood-diffuse_122.jpg", 1.2, (0.30, 0.21, 0.16))
    lacquer = plain("lak", "wood-diffuse_122.jpg", 1.6, (0.78, 0.13, 0.08))
    boards = plain("prkna", "wood-90_diffuse.jpg", 1.4, (0.66, 0.52, 0.40))
    bark = plain("kura", "wood-90_diffuse.jpg", 0.9, (0.36, 0.27, 0.20))
    stone = plain("kamen", "Concrete Bare_BaseColor.jpg", 1.2, (0.46, 0.46, 0.43))
    straw = plain("slama", "Plaster_basecolor.jpg", 0.3, (0.72, 0.56, 0.27))
    hide = plain("kuze", "Plaster_basecolor.jpg", 0.8, (0.80, 0.70, 0.52))
    bone = plain("kost", "Plaster_basecolor.jpg", 0.5, (0.78, 0.72, 0.58))
    bronze = plain("bronz", "Concrete Bare_BaseColor.jpg", 1.0, (0.24, 0.27, 0.20))
    steel = plain("ocel", "Concrete Bare_BaseColor.jpg", 0.8, (0.62, 0.64, 0.68))
    tiles = plain("tasky", "Concrete Bare_BaseColor.jpg", 1.7, (0.27, 0.30, 0.35))
    red, cream, rope, ink, gold = (color(n, c) for n, c in dict(cervena=(0.42, 0.018, 0.012), rezna=(0.66, 0.55, 0.33), provaz=(0.16, 0.12, 0.07), inkoust=(0.02, 0.018, 0.02), zlato=(0.60, 0.36, 0.07)).items())
    done, shift = set(), 0.0

    def piece(name):
        nonlocal shift
        assert PIECES["vybava"][round(shift / 6.0)] == name, name
        bpy.context.view_layer.update()
        shift += 6.0
        for o in [o for o in bpy.context.scene.objects if o.name not in done]:
            o.matrix_world = Matrix.Translation((shift, 0, 0)) @ o.matrix_world
            done.add(o.name)

    def beam(a, b, r, mat, n=8, top=None):
        """Tyc z bodu a do bodu b"""
        a, b = Vector(a), Vector(b)
        o = rod(*((a + b) / 2), r, (b - a).length, mat, n=n, top=top)
        o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
        return o

    def ball(x, y, z, r, mat, scale=(1, 1, 1), seg=14):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(6, seg * 2 // 3), radius=r, location=(x, y, z))
        o = put(mat, smooth=True)
        o.scale = scale
        return o

    def roof(z, half, depth, rise, mat=tiles, over=0.0):
        """Sedlova strecha s taskami, hreben podle X"""
        tilt = math.degrees(math.atan2(rise, depth))
        slant = math.hypot(rise, depth)
        for s in (-1, 1):
            box(0, s * depth / 2, z + rise / 2, half * 2, slant + over, 0.06, boards, (-s * tilt, 0, 0), 0)
            for k in range(int(half * 2 / 0.27) + 1):
                rod(-half + 0.04 + k * 0.27, s * depth / 2, z + rise / 2 + 0.045, 0.05, slant + over, mat, (90 - s * tilt, 0, 0), 7)
        rod(0, 0, z + rise + 0.05, 0.09, half * 2 + 0.12, mat, (0, 90, 0), 9)

    def skull(x, y, z, s=1.0, turn=0.0):
        """Rohata lebka celem k -Y"""
        parts = [ball(x, y, z, 0.13 * s, bone, (0.85, 1.05, 0.9)), box(x, y - 0.09 * s, z - 0.10 * s, 0.13 * s, 0.13 * s, 0.10 * s, bone, bevel=0.02)]
        for e in (-1, 1):
            parts.append(ball(x + e * 0.05 * s, y - 0.115 * s, z + 0.0 * s, 0.034 * s, ink, seg=8))
            parts.append(beam((x + e * 0.10 * s, y, z + 0.05 * s), (x + e * 0.27 * s, y - 0.03 * s, z + 0.13 * s), 0.035 * s, bone, 7, 0.024 * s))
            parts.append(beam((x + e * 0.27 * s, y - 0.03 * s, z + 0.13 * s), (x + e * 0.31 * s, y - 0.08 * s, z + 0.32 * s), 0.024 * s, bone, 7, 0.003))
        return parts

    # velky buben taiko na lakovanem stojanu
    for k in range(9):
        t = -0.42 + k * 0.105
        rod(0, t, 1.15, 0.50 + 0.09 * math.cos(t / 0.42 * math.pi / 2), 0.107, lacquer, (90, 0, 0), 28)
    for s in (-1, 1):
        rod(0, s * 0.482, 1.15, 0.50, 0.014, hide, (90, 0, 0), 28)
        rod(0, s * 0.490, 1.15, 0.15, 0.010, ink, (90, 0, 0), 20)
        for k in range(24):
            a = k * math.pi / 12
            ball(0.505 * math.cos(a), s * 0.45, 1.15 + 0.505 * math.sin(a), 0.020, gold, seg=6)
        for x in (-0.62, 0.62):
            beam((x, s * 0.42, 0), (x * 0.80, s * 0.16, 1.35), 0.055, dark, 4)
    for x in (-0.60, 0.60):
        box(x, 0, 0.09, 0.12, 1.05, 0.14, dark)
    for y in (-0.30, 0.30):
        box(0, y, 0.52, 1.25, 0.09, 0.10, dark)
    for x in (-0.16, 0.16):
        beam((x, -0.62, 0.62), (x + 0.08, -0.34, 0.60), 0.022, wood, 8)
    piece("buben")

    # stojan s kopimi a mecemi
    for x in (-1.0, 1.0):
        box(x, 0, 0.75, 0.10, 0.10, 1.5, dark)
        box(x, 0, 0.05, 0.12, 0.80, 0.10, dark)
    for z in (0.50, 1.35):
        box(0, 0, z, 2.1, 0.07, 0.09, dark)
    for k in range(6):
        x = -0.80 + k * 0.32
        beam((x, 0.14, 0.02), (x + rnd.uniform(-0.03, 0.03), -0.06, 2.25), 0.017, (lacquer, wood)[k % 2], 7)
        rod(x, -0.075, 2.27, 0.026, 0.10, gold, n=8)
        o = rod(x, -0.09, 2.47, 0.034, 0.36, steel, n=4, top=0.002)
        o.scale = (1.0, 0.35, 1.0)
        beam((x, -0.065, 2.14), (x, -0.085, 2.21), 0.045, red, 8, 0.02)
    for k, z in enumerate((0.72, 0.92, 1.12)):
        beam((-0.55, -0.11, z), (0.62, -0.11, z + 0.03), 0.020, (ink, lacquer, ink)[k], 7)
        beam((0.62, -0.11, z + 0.03), (0.66, -0.11, z + 0.031), 0.046, gold, 10)
        beam((0.66, -0.11, z + 0.031), (0.90, -0.11, z + 0.04), 0.020, cream, 7)
    piece("stojan")

    # slameny panak ve stare zbroji
    rod(0, 0, 0.95, 0.045, 1.9, dark, n=8)
    box(0, 0, 0.05, 0.75, 0.10, 0.10, dark)
    box(0, 0, 0.05, 0.10, 0.75, 0.10, dark)
    rod(0, 0, 1.12, 0.19, 0.62, straw, n=14, top=0.235)
    rod(0, 0, 1.44, 0.65 / 2, 0.02, rope, n=4)
    beam((-0.66, 0, 1.36), (0.66, 0, 1.36), 0.075, straw, 10)
    for x in (-0.66, -0.35, 0.35, 0.66):
        rod(x, 0, 1.36, 0.082, 0.03, rope, (0, 90, 0), 10)
    ball(0, 0, 1.68, 0.15, straw, (0.95, 0.95, 1.15))
    rod(0, 0, 1.53, 0.135, 0.03, rope, n=12)
    for z in (0.90, 1.02, 1.14, 1.26):
        rod(0, 0, z, 0.245 + (z - 0.9) * 0.05, 0.095, (ink, lacquer)[round((z - 0.9) / 0.12) % 2], n=14, top=0.225 + (z - 0.9) * 0.05)
    rod(0, 0, 1.83, 0.20, 0.12, ink, n=14, top=0.09)
    rod(0, 0, 1.77, 0.245, 0.03, lacquer, n=14, top=0.20)
    for e in (-1, 1):
        beam((e * 0.05, -0.17, 1.82), (e * 0.17, -0.20, 2.06), 0.020, gold, 5, 0.004)
    piece("panak")

    # slameny terc se sipy
    for x in (-0.45, 0.45):
        beam((x, 0.02, 0), (x * 0.75, 0.0, 1.65), 0.040, dark, 7)
        beam((x * 0.9, 0.70, 0), (x * 0.75, 0.02, 1.45), 0.035, dark, 7)
    box(0, 0, 0.55, 0.95, 0.07, 0.07, dark)
    rod(0, -0.12, 1.10, 0.52, 0.20, straw, (90, 0, 0), 26)
    for k, (r, m) in enumerate(((0.47, cream), (0.36, ink), (0.27, cream), (0.17, red))):
        rod(0, -0.224 - k * 0.004, 1.10, r, 0.008, m, (90, 0, 0), 26)
    for x, z in ((0.06, 1.16), (-0.13, 1.02), (0.22, 1.25), (-0.05, 0.86)):
        beam((x, -0.20, z), (x + rnd.uniform(-0.04, 0.04), -0.82, z + rnd.uniform(0.0, 0.07)), 0.008, wood, 5)
        for a in (0, 90):
            box(x, -0.76, z + 0.03, 0.055, 0.14, 0.003, cream, (0, a, 0), 0)
    piece("terc")

    # strazni vez jagura
    for x in (-1, 1):
        for y in (-1, 1):
            beam((x * 1.05, y * 1.05, 0), (x * 0.82, y * 0.82, 3.6), 0.095, dark, 8)
            box(x * 0.82, y * 0.82, 4.75, 0.11, 0.11, 2.1, dark)
            box(x * 1.05, y * 1.05, 0.08, 0.36, 0.36, 0.18, stone, bevel=0.03)
    for z, w in ((1.2, 1.0), (2.4, 0.92)):
        for s in (-1, 1):
            box(0, s * w, z, 2 * w, 0.07, 0.10, dark)
            box(s * w, 0, z, 0.07, 2 * w, 0.10, dark)
    for s in (-1, 1):
        beam((-1.0, s * 1.0, 0.2), (0.92, s * 0.92, 2.4), 0.040, dark, 6)
        beam((s * 1.0, 1.0, 0.2), (s * 0.92, -0.92, 2.4), 0.040, dark, 6)
    for k in range(9):
        box(-1.04 + k * 0.26, 0, 3.66, 0.245, 2.35, 0.06, boards, bevel=0.004)
    for s in (-1, 1):
        for z in (4.05, 4.45):
            box(0, s * 1.08, z, 2.3, 0.06, 0.08, lacquer)
            box(s * 1.08, 0, z, 0.06, 2.3, 0.08, lacquer)
        for k in range(9):
            box(-1.0 + k * 0.25, s * 1.08, 4.08, 0.10, 0.035, 0.75, boards, bevel=0.004)
            box(s * 1.08, -1.0 + k * 0.25, 4.08, 0.035, 0.10, 0.75, boards, bevel=0.004)
    roof(5.72, 1.55, 1.45, 0.85, over=0.25)
    for s in (-1, 1):
        box(0, s * 0.82, 5.72, 2.0, 0.10, 0.12, dark)
        mesh([(s * 1.42, -1.2, 5.78), (s * 1.42, 1.2, 5.78), (s * 1.42, 0, 6.52)], [(0, 1, 2)], boards).modifiers.new("tloustka", "SOLIDIFY").thickness = 0.04
    for k in range(12):
        beam((-0.24, -1.16 + 0.018 * k, 0.28 + k * 0.29), (0.24, -1.16 + 0.018 * k, 0.28 + k * 0.29), 0.022, wood, 6)
    for x in (-0.26, 0.26):
        beam((x, -1.20, 0), (x, -0.98, 3.75), 0.032, wood, 6)
    rod(0.55, -0.80, 5.10, 0.13, 0.26, bronze, n=14, top=0.075)
    piece("vez")

    # chramovy zvon pod strechou
    for x in (-1, 1):
        for y in (-1, 1):
            beam((x * 1.22, y * 1.00, 0.25), (x * 1.02, y * 0.82, 2.75), 0.095, lacquer, 12)
            rod(x * 1.22, y * 1.00, 0.24, 0.19, 0.16, stone, n=14)
    box(0, 0, 0.09, 3.3, 2.9, 0.20, stone, bevel=0.03)
    for s in (-1, 1):
        for z in (0.95, 2.55):
            w = 1.22 - 0.2 * (z - 0.25) / 2.5
            box(0, s * (w - 0.21), z, 2 * w, 0.08, 0.13, lacquer)
            box(s * w, 0, z, 0.08, 2 * (w - 0.21), 0.13, lacquer)
    box(0, 0, 2.72, 2.5, 0.16, 0.18, dark)
    prof = ((0.46, 0.78), (0.47, 0.86), (0.445, 0.92), (0.43, 1.25), (0.415, 1.60), (0.38, 1.86), (0.29, 2.00), (0.13, 2.08), (0.0, 2.10))
    v = [(r * math.cos(k * math.pi / 14), r * math.sin(k * math.pi / 14), z) for r, z in prof for k in range(28)]
    f = [(j * 28 + k, j * 28 + (k + 1) % 28, (j + 1) * 28 + (k + 1) % 28, (j + 1) * 28 + k) for j in range(len(prof) - 1) for k in range(28)]
    mesh(v, f, bronze, smooth=True).modifiers.new("tloustka", "SOLIDIFY").thickness = -0.05
    for z, r in ((1.12, 0.445), (1.58, 0.425), (1.80, 0.40)):
        rod(0, 0, z, r, 0.030, bronze, n=28)
    for k in range(36):
        a, z = (k % 12) * math.pi / 6, 1.64 + (k // 12) * 0.055
        ball(0.415 * math.cos(a), 0.415 * math.sin(a), z, 0.018, bronze, seg=6)
    rod(0, -0.445, 1.02, 0.085, 0.03, bronze, (90, 0, 0), 14)
    beam((0, 0, 2.08), (0, 0, 2.66), 0.045, bronze, 8)
    beam((-0.15, -1.75, 1.05), (0.0, -0.62, 1.05), 0.085, wood, 12)
    for y in (-1.45, -0.85):
        beam((-0.08, y, 1.10), (-0.05, y * 0.55, 2.62), 0.010, rope, 5)
    roof(2.86, 1.95, 1.75, 0.95, over=0.25)
    for s in (-1, 1):
        mesh([(s * 1.78, -1.45, 2.92), (s * 1.78, 1.45, 2.92), (s * 1.78, 0, 3.74)], [(0, 1, 2)], lacquer).modifiers.new("tloustka", "SOLIDIFY").thickness = 0.05
    piece("zvon")

    # bronzova kadidelnice na kamennem soklu
    box(0, 0, 0.14, 1.15, 1.15, 0.28, stone, bevel=0.03)
    box(0, 0, 0.36, 0.85, 0.85, 0.18, stone, bevel=0.03)
    for k in range(3):
        a = k * 2.094 + 0.5
        beam((0.30 * math.cos(a), 0.30 * math.sin(a), 0.44), (0.36 * math.cos(a), 0.36 * math.sin(a), 0.78), 0.055, bronze, 9, 0.075)
    prof = ((0.20, 0.72), (0.40, 0.78), (0.50, 0.95), (0.47, 1.12), (0.42, 1.18), (0.50, 1.26), (0.46, 1.26), (0.38, 1.17))
    v = [(r * math.cos(k * math.pi / 12), r * math.sin(k * math.pi / 12), z) for r, z in prof for k in range(24)]
    f = [(j * 24 + k, j * 24 + (k + 1) % 24, (j + 1) * 24 + (k + 1) % 24, (j + 1) * 24 + k) for j in range(len(prof) - 1) for k in range(24)]
    mesh(v, f, bronze, smooth=True)
    rod(0, 0, 1.14, 0.40, 0.05, hide, n=20)
    for s in (-1, 1):
        beam((s * 0.46, 0, 1.05), (s * 0.66, 0, 1.20), 0.035, bronze, 8)
        beam((s * 0.66, 0, 1.20), (s * 0.64, 0, 1.48), 0.035, bronze, 8, 0.025)
    for k in range(9):
        a, r = k * 2.4, 0.09 * math.sqrt(k)
        beam((r * math.cos(a), r * math.sin(a), 1.14), (r * 1.15 * math.cos(a), r * 1.15 * math.sin(a), 1.42 + rnd.uniform(-0.06, 0.05)), 0.008, (red, wood)[k % 2], 5)
    piece("kadidlo")

    # tri kamenne sosky Jizo s cervenymi bryndacky a cepickami
    box(0, 0, 0.10, 1.75, 0.62, 0.20, stone, (0, 0, 1), 0.04)
    for k, (x, s) in enumerate(((-0.55, 0.86), (0.0, 1.0), (0.54, 0.80))):
        rod(x, 0, 0.20 + 0.05 * s, 0.20 * s, 0.10 * s, stone, n=14, top=0.17 * s)
        rod(x, 0, 0.20 + 0.36 * s, 0.165 * s, 0.55 * s, stone, n=14, top=0.105 * s)
        ball(x, 0, 0.20 + 0.76 * s, 0.135 * s, stone, (0.95, 0.95, 1.08))
        ball(x, -0.10 * s, 0.20 + 0.47 * s, 0.050 * s, stone, (1.4, 1, 1), 10)
        rod(x, -0.025 * s, 0.20 + 0.52 * s, 0.165 * s, 0.20 * s, red, n=12, top=0.115 * s)
        o = ball(x, 0.01 * s, 0.20 + 0.81 * s, 0.143 * s, red, (1, 1, 0.85))
        rod(x, 0.005, 0.20 + 0.785 * s, 0.148 * s, 0.030 * s, red, n=16)
        for e in (-1, 1):
            box(x + e * 0.045 * s, -0.127 * s, 0.20 + 0.755 * s, 0.045 * s, 0.010, 0.010 * s, ink, (0, e * 8, 0), 0)
    rod(0.26, -0.24, 0.27, 0.05, 0.14, hide, n=10, top=0.035)
    piece("jizo")

    # stojan s drevenymi tabulkami ema
    for x in (-1.0, 1.0):
        box(x, 0, 0.92, 0.09, 0.09, 1.84, lacquer)
        box(x, 0, 0.05, 0.13, 0.55, 0.10, dark)
    for z in (0.70, 1.10, 1.50):
        box(0, 0, z, 2.05, 0.045, 0.055, dark)
        for k in range(11):
            x, a = -0.86 + k * 0.172, rnd.uniform(-7, 7)
            mesh([(x - 0.07, -0.05, z - 0.17), (x + 0.07, -0.05, z - 0.17), (x + 0.07, -0.05, z - 0.07), (x, -0.05, z - 0.025), (x - 0.07, -0.05, z - 0.07)], [(0, 1, 2, 3, 4)], (boards, straw, boards)[k % 3]).modifiers.new("tloustka", "SOLIDIFY").thickness = 0.012
            for w in range(2):
                box(x - 0.02 + 0.04 * w, -0.060, z - 0.12, 0.010, 0.004, 0.07, ink, (0, a, 0), 0)
            box(x, -0.045, z - 0.01, 0.006, 0.008, 0.05, red, bevel=0)
    roof(1.86, 1.25, 0.42, 0.24, over=0.08)
    piece("tabulky")

    # palisada z prisekanych klad, dilec 3 m
    for k in range(11):
        x, h, r = -1.36 + k * 0.272, rnd.uniform(2.25, 2.85), rnd.uniform(0.115, 0.145)
        lean = rnd.uniform(-0.05, 0.05)
        beam((x, 0, -0.4), (x + lean, rnd.uniform(-0.04, 0.04), h), r, bark, 9, r * 0.9)
        rod(x + lean, 0, h + 0.17, r * 0.9, 0.36, wood, n=9, top=0.012)
    for z in (0.85, 1.85):
        beam((-1.5, 0.15, z), (1.5, 0.15, z + 0.04), 0.060, bark, 7)
        for k in range(6):
            box(-1.22 + k * 0.49, 0.10, z + 0.02, 0.06, 0.24, 0.15, rope, (0, 0, 18), 0)
    for k in (3, 8):
        skull(-1.36 + k * 0.272, -0.20, 1.98, 0.95)
    piece("palisada")

    # skreti totem s lebkami
    rod(0, 0, 1.75, 0.16, 3.5, bark, n=10, top=0.12)
    for k in range(7):
        a = k * 0.898
        ball(0.36 * math.cos(a), 0.36 * math.sin(a), 0.10, 0.19, stone, (1.1, 0.9, 0.75), 9)
    beam((-1.0, 0, 2.72), (1.0, 0, 2.86), 0.060, bark, 8, 0.045)
    skull(0, -0.24, 3.02, 2.1)
    for x, z in ((-0.62, 2.40), (0.66, 2.50), (0.0, 2.05)):
        beam((x, -0.02, z + 0.36), (x, -0.06, z + 0.10), 0.008, rope, 5)
        skull(x, -0.10, z, 0.85)
    for k in range(3):
        rod(0, 0, 1.15 + k * 0.22, 0.175, 0.10, (red, cream, red)[k], n=10)
    for s in (-1, 1):
        v = [(s * (0.86 + 0.22 * i / 2) + 0.05 * math.sin(j * 1.7 + i), 0.03 * math.sin(j + i), 2.80 - 1.25 * j / 6 * (1 - 0.22 * ((i + j) % 2))) for j in range(7) for i in range(3)]
        mesh(v, [(j * 3 + i, j * 3 + i + 3, j * 3 + i + 4, j * 3 + i + 1) for j in range(6) for i in range(2)], red, smooth=True).modifiers.new("tloustka", "SOLIDIFY").thickness = 0.012
        beam((0, 0, 0.35), (s * 0.85, 0.22, 0.0), 0.055, bark, 7)
    piece("totem")

    # klec z klacku
    for x in (-0.75, 0.75):
        for y in (-0.60, 0.60):
            rod(x, y, 0.80, 0.055, 1.6, bark, n=8)
    for z in (0.12, 0.85, 1.52):
        for s in (-1, 1):
            beam((-0.82, s * 0.60, z), (0.82, s * 0.60, z + 0.02), 0.040, bark, 7)
            beam((s * 0.75, -0.67, z + 0.05), (s * 0.75, 0.67, z + 0.03), 0.040, bark, 7)
    for k in range(7):
        x = -0.56 + k * 0.187
        for s in (-1, 1):
            rod(x, s * 0.60, 0.82, 0.024, 1.45, wood, (0, rnd.uniform(-2, 2), 0), 6)
        beam((x, -0.62, 1.58), (x, 0.62, 1.58), 0.026, wood, 6)
    for k in range(5):
        for s in (-1, 1):
            rod(s * 0.75, -0.40 + k * 0.2, 0.82, 0.024, 1.45, wood, n=6)
    box(0, 0, 0.06, 1.5, 1.2, 0.05, boards)
    ball(0.25, 0.1, 0.16, 0.20, straw, (1.6, 1.3, 0.35))
    piece("klec")

    # smerovnik na rozcesti
    beam((0, 0, -0.3), (0.03, 0, 2.35), 0.070, bark, 9, 0.060)
    for z, s, a in ((2.05, 1, 4), (1.66, -1, -6), (1.28, 1, 9)):
        v = [(s * p, y, q) for y in (-0.095, -0.060) for p, q in ((-0.28, -0.11), (0.72, -0.11), (0.90, 0.0), (0.72, 0.11), (-0.28, 0.11))]
        o = mesh(v, [f[::s] for f in [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)]], boards)
        o.location, o.rotation_euler = (0, 0, z), (0, math.radians(-a), 0)
        for i, sign in enumerate(flag({4: "城山", -6: "神社", 9: "村道"}[a])):
            sign.location, sign.scale = (s * (0.12 + 0.30 * i), -0.101, z + s * math.tan(math.radians(a)) * (0.12 + 0.30 * i)), (0.5, 0.5, 0.5)
            sign.data.materials.append(ink)
    for k in range(5):
        a = k * 1.257
        ball(0.17 * math.cos(a), 0.17 * math.sin(a), 0.03, 0.12, stone, (1.1, 0.9, 0.7), 8)
    rod(0.03, 0, 2.38, 0.12, 0.10, tiles, n=9, top=0.02)
    piece("smerovnik")

    # mala kaplicka hokora u cesty
    box(0, 0, 0.16, 1.30, 1.10, 0.34, stone, bevel=0.04)
    box(0, 0, 0.42, 1.05, 0.88, 0.20, stone, bevel=0.03)
    box(0, 0.05, 0.92, 0.80, 0.62, 0.80, lacquer)
    box(0, -0.275, 0.90, 0.52, 0.02, 0.58, ink, bevel=0)
    for x in (-0.13, 0.13):
        box(x, -0.292, 0.90, 0.24, 0.02, 0.56, boards, bevel=0.004)
        for w in (-0.06, 0.0, 0.06):
            box(x + w, -0.306, 0.98, 0.014, 0.012, 0.32, dark, bevel=0)
    for x in (-0.42, 0.42):
        for y in (-0.38, 0.36):
            box(x, y, 0.92, 0.06, 0.06, 0.85, lacquer)
    roof(1.30, 0.75, 0.72, 0.38, over=0.12)
    for s in (-1, 1):
        mesh([(s * 0.66, -0.55, 1.34), (s * 0.66, 0.55, 1.34), (s * 0.66, 0, 1.64)], [(0, 1, 2)], lacquer).modifiers.new("tloustka", "SOLIDIFY").thickness = 0.03
    for k in range(9):
        t = k / 8
        ball(-0.42 + 0.84 * t, -0.44, 1.27 - 0.10 * math.sin(t * math.pi), 0.045, straw, (1.2, 1, 1), 8)
    for x in (-0.20, 0.02, 0.23):
        box(x, -0.46, 1.06, 0.055, 0.006, 0.17, cream, (0, 0, 0), 0)
    for x in (-0.30, 0.30):
        rod(x, -0.48, 0.60, 0.040, 0.16, hide, n=10, top=0.026)
    piece("kaplicka")

    # rybarska lodka
    rows = []
    for i in range(13):
        t = i / 12 * 2 - 1
        w, lift = 0.62 * (1 - abs(t) ** 2.6) + 0.03, 0.34 * abs(t) ** 2.4
        rows.append([(2.35 * t, w * a, lift + 0.05 + 0.42 * (abs(a) ** 2.2)) for a in (-1, -0.8, -0.45, 0, 0.45, 0.8, 1)])
    v = [p for r in rows for p in r]
    o = mesh(v, [(i * 7 + j, i * 7 + j + 1, i * 7 + j + 8, i * 7 + j + 7) for i in range(12) for j in range(6)], boards, smooth=True)
    o.modifiers.new("tloustka", "SOLIDIFY").thickness = 0.05
    for s in (0, 6):
        for a, b in zip(rows, rows[1:]):
            beam(a[s], b[s], 0.035, dark, 6)
    for x in (-1.0, 0.1, 1.1):
        box(x, 0, 0.36, 0.22, 1.02, 0.045, boards)
    beam((-1.9, 0.30, 0.55), (1.3, -0.35, 0.62), 0.022, wood, 7)
    box(1.55, -0.40, 0.63, 0.55, 0.13, 0.025, wood, (0, 0, -11.5), 0.004)
    rod(-0.45, 0.05, 0.27, 0.16, 0.28, straw, n=12, top=0.20)
    ball(0.65, 0.05, 0.22, 0.20, rope, (1.3, 1.1, 0.5), 10)
    piece("lodka")

    # roztrzena valecna zastava
    rod(0, 0, 2.05, 0.030, 4.1, dark, (0, 3, 0), 8)
    beam((0.10, 0, 3.86), (0.86, 0, 3.80), 0.016, dark, 6)
    strips = (9, 7, 10, 6, 8)  # kam ktery pruh latky dosahne
    v = [(0.12 + 0.70 * i / 5 - 0.012 * j, 0.05 * math.sin(i * 1.2 + j * 0.8) * (0.3 + j / 10), 3.80 - 2.5 * j / 10 + rnd.uniform(-0.03, 0.03)) for j in range(11) for i in range(6)]
    mesh(v, [(j * 6 + i, j * 6 + i + 6, j * 6 + i + 7, j * 6 + i + 1) for j in range(10) for i in range(5) if j < strips[i]], ink, smooth=True).modifiers.new("tloustka", "SOLIDIFY").thickness = 0.008
    for s in (-1, 1):
        rod(0.45, s * 0.052, 3.16, 0.20, 0.006, cream, (90, 0, 0), 20)
        rod(0.45, s * 0.057, 3.16, 0.13, 0.006, ink, (90, 0, 0), 20)
    piece("zastava")

    bpy.context.view_layer.update()
    o = merge(lambda o: True)
    unwrap(o, 0.0006)
    log("trojuhelniku", triangles(o))
    bake(o, None, 2048 if sys.argv[-1] == "rychle" else 4096)
    return o


def bambus():
    """Trs bambusu vysoky 11 m: osm stebel s kolinky a listy jako tenke trojuhelniky, bez pruhledne textury, aby haj nestal vykon"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import random
    rnd = random.Random(12)
    culm = plain("steblo", "Plaster_basecolor.jpg", 0.6, (0.27, 0.44, 0.11))
    ring, old = color("kolinko", (0.46, 0.50, 0.26)), plain("stare", "Plaster_basecolor.jpg", 0.6, (0.50, 0.46, 0.16))
    leaves = [color(f"list{k}", c) for k, c in enumerate(((0.15, 0.32, 0.05), (0.22, 0.42, 0.07), (0.36, 0.48, 0.10)))]
    packs = [([], []) for _ in leaves]
    for s in range(8):
        a, r = s * 2.4, 0.16 + 0.24 * math.sqrt(s)
        x, y, high, thick = r * math.cos(a), r * math.sin(a), rnd.uniform(8.6, 11.2), rnd.uniform(0.042, 0.062)
        lean, dirn = rnd.uniform(0.5, 1.7), a + rnd.uniform(-0.6, 0.6)
        at = lambda t: Vector((x + lean * t ** 2.4 * math.cos(dirn), y + lean * t ** 2.4 * math.sin(dirn), high * t * (1 - 0.03 * t * t)))
        n, w = 11, 7
        v = [tuple(at(j / n) + Vector((math.cos(k * 2 * math.pi / w), math.sin(k * 2 * math.pi / w), 0)) * thick * (1 - 0.72 * j / n)) for j in range(n + 1) for k in range(w)]
        mesh(v, [(j * w + k, j * w + (k + 1) % w, (j + 1) * w + (k + 1) % w, (j + 1) * w + k) for j in range(n) for k in range(w)], old if s == 5 else culm, smooth=True)
        for j in range(1, 9):
            p = at(j / n * 0.93 + 0.02)
            rod(*p, thick * (1.16 - 0.72 * j / n), 0.035, ring, n=7)
        for b in range(42):
            t = 0.34 + 0.66 * ((b + rnd.random()) / 42) ** 0.75
            p, h = at(t), rnd.uniform(0, 6.283)
            reach = rnd.uniform(0.35, 1.05) * (1.25 - 0.55 * t)
            for q in range(5):
                k = (q + 1) / 5
                o = p + Vector((math.cos(h) * reach * k, math.sin(h) * reach * k, 0.22 * k - 0.38 * k * k))
                for _ in range(2):
                    c, l = h + rnd.uniform(-1.2, 1.2), rnd.uniform(0.32, 0.52)
                    d, side = Vector((math.cos(c), math.sin(c), rnd.uniform(-0.9, -0.25))).normalized() * l, Vector((-math.sin(c), math.cos(c), rnd.uniform(-0.3, 0.3))) * l * 0.13
                    vs, fs = packs[rnd.choice((0, 0, 1, 1, 2))]
                    i = len(vs)
                    vs += [tuple(o), tuple(o + d * 0.38 + side), tuple(o + d), tuple(o + d * 0.38 - side)]
                    fs.append((i, i + 1, i + 2, i + 3))
    for m, (vs, fs) in zip(leaves, packs):
        mesh(vs, fs, m)
    bpy.context.view_layer.update()
    o = merge(lambda o: True)
    unwrap(o, 0.002)
    bake(o, None, 2048)
    leaf_roots(o)
    return o


def leaf_roots(o):
    """Kazdy list (ctyri vrcholy pro sebe) dostane do dalsich dvou rozvinuti cestu ke sve stopce v metrech; kolem kamery se do ni v M_Stalk stahne a zmizi"""
    move = np.zeros((len(o.data.vertices), 3), "f")
    b = bmesh.new()
    b.from_mesh(o.data)
    leaves = 0
    for f in b.faces:
        if len(f.verts) == 4 and all(len(v.link_faces) == 1 for v in f.verts):
            root = min(f.verts, key=lambda v: v.index)
            leaves += 1
            for v in f.verts:
                move[v.index] = root.co - v.co
    b.free()
    log("listu", leaves)
    corner = np.empty(len(o.data.loops), "i4")
    o.data.loops.foreach_get("vertex_index", corner)
    for name, pair in (("Stopka", move[corner][:, :2]), ("StopkaZ", np.stack([move[corner][:, 2], np.zeros(len(corner), "f")], 1))):
        o.data.uv_layers.new(name=name, do_init=False).data.foreach_set("uv", pair.astype("f").ravel())
    o.data.uv_layers.active = o.data.uv_layers["Atlas"]


def lekniny():
    """Shluk leknini s dvema lotosy, prumer 2,4 m, lezi na hladine"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import random
    rnd = random.Random(5)
    pads = [plain(f"list{k}", "Plaster_basecolor.jpg", 0.5, c) for k, c in enumerate(((0.10, 0.27, 0.06), (0.16, 0.34, 0.08), (0.24, 0.30, 0.09)))]
    pink, tip, gold = color("okvet", (0.80, 0.36, 0.48)), color("spicka", (0.90, 0.72, 0.78)), color("zlato", (0.72, 0.45, 0.06))
    spots = []
    for _ in range(300):
        x, y, r = rnd.uniform(-1.1, 1.1), rnd.uniform(-1.1, 1.1), rnd.uniform(0.16, 0.34)
        if len(spots) < 13 and math.hypot(x, y) < 1.15 and all(math.hypot(x - a, y - b) > (r + c) * 0.92 for a, b, c in spots):
            spots.append((x, y, r))
    for k, (x, y, r) in enumerate(spots):
        turn, z = rnd.uniform(0, 6.283), 0.012 + 0.003 * k
        v = [(x, y, z)] + [(x + r * math.cos(turn + 0.16 + j * 5.96 / 17), y + r * math.sin(turn + 0.16 + j * 5.96 / 17), z + 0.012 + 0.012 * math.sin(j * 1.9)) for j in range(18)]
        mesh(v, [(0, j, j + 1) for j in range(1, 18)], pads[k % 3], smooth=True)
    for x, y, s in ((spots[0][0] + 0.10, spots[0][1] - 0.05, 1.0), (spots[3][0], spots[3][1] + 0.08, 0.75)):
        for ring, (n, tilt, l) in enumerate(((9, 0.35, 0.21), (8, 0.75, 0.20), (6, 1.15, 0.16))):
            for j in range(n):
                a = j * 2 * math.pi / n + ring * 0.35
                d, side, up = Vector((math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt))) * l * s, Vector((-math.sin(a), math.cos(a), 0)) * 0.055 * s, Vector((x, y, 0.05 + 0.02 * ring))
                mesh([tuple(up), tuple(up + d * 0.55 + side), tuple(up + d), tuple(up + d * 0.55 - side)], [(0, 1, 2, 3)], pink if ring < 2 else tip, smooth=True)
        rod(x, y, 0.13 * s + 0.03, 0.030 * s, 0.07 * s, gold, n=9, top=0.042 * s)
    bpy.context.view_layer.update()
    o = merge(lambda o: True)
    unwrap(o, 0.003)
    bake(o, None, 1024)
    return o


def rakosi():
    """Trs rakosi s doutniky, vysoky 2 m"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import random
    rnd = random.Random(6)
    blades = [color(f"list{k}", c) for k, c in enumerate(((0.17, 0.30, 0.07), (0.27, 0.36, 0.10), (0.42, 0.38, 0.16)))]
    cone = color("doutnik", (0.16, 0.07, 0.03))
    for k in range(46):
        a, r = rnd.uniform(0, 6.283), 0.42 * math.sqrt(rnd.random())
        h, lean, w = rnd.uniform(1.0, 2.0), rnd.uniform(0.10, 0.55), rnd.uniform(0.010, 0.019)
        b = a + rnd.uniform(-0.8, 0.8)
        c, s = math.cos(b), math.sin(b)
        v = []
        for j in range(5):
            t = j / 4
            p = Vector((r * math.cos(a) + c * lean * t * t, r * math.sin(a) + s * lean * t * t, h * t * (1 - 0.12 * t * t)))
            v += [tuple(p + Vector((-s, c, 0)) * w * (1 - t ** 3)), tuple(p - Vector((-s, c, 0)) * w * (1 - t ** 3))]
        mesh(v, [(j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2) for j in range(4)], blades[k % 3], smooth=True)
    for k in range(6):
        a, r, h = k * 2.4, 0.12 + 0.05 * k, rnd.uniform(1.5, 2.0)
        rod(r * math.cos(a), r * math.sin(a), h / 2, 0.007, h, blades[1], n=5)
        rod(r * math.cos(a), r * math.sin(a), h - 0.10, 0.024, 0.20, cone, n=8, top=0.020)
    bpy.context.view_layer.update()
    o = merge(lambda o: True)
    unwrap(o, 0.003)
    bake(o, None, 1024)
    return o


if __name__ == "__main__":
    o = globals()[NAME]()
    preview(o)
    if NAME in PIECES:
        only(o)
        save_pieces(o)
    else:
        save(o)
    log("hotovo")
