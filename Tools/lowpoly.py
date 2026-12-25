"""Maly stavebnik low-poly modelu: trubky a koule s barvou ve vrcholech, vse jednim materialem."""
import math
import os
import random

import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()


def out(*a):
    unreal.log("MAKE " + " ".join(str(x) for x in a))


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    length = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / length, a[1] / length, a[2] / length)


def run_import(path, folder, name, options=None):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=path, destination_path=folder, destination_name=name, automated=True, save=False, replace_existing=True).items():
        t.set_editor_property(k, v)
    if options:
        t.set_editor_property("options", options)
        t.set_editor_property("factory", unreal.FbxFactory())
    TOOLS.import_asset_tasks([t])
    return [str(p) for p in t.get_editor_property("imported_object_paths")]


def icon(name, folder="Ikony"):
    """Obrazek z make_icons.py; pri uplne prvnim spusteni jeste neni"""
    file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", folder, name + ".png")
    if not os.path.exists(file):
        out("CHYBI ikona", name)
        return None
    run_import(file, "/Game/Metin/Icons", f"T_{name}")
    tex = unreal.load_asset(f"/Game/Metin/Icons/T_{name}")
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("never_stream", True)
    EAL.save_loaded_asset(tex, False)
    return tex


def texture(path, name, kind, folder="/Game/Metin/Nature/Textures"):
    full = f"{folder}/{name}"
    if not EAL.does_asset_exist(full):
        run_import(path, folder, name)
    tex = unreal.load_asset(full)
    if not tex:
        out("CHYBA textura", path)
        return None
    if kind == "normal":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("flip_green_channel", "_nor_gl_" in path)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    elif kind == "alpha":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_ALPHA)
        tex.set_editor_property("srgb", False)
    elif kind == "masks":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    if "/textures/" in path.replace("\\", "/"):
        # vetsi by se na obrazovce nepoznala; slabsi karty si pri Nizke kvalite vezmou polovinu
        tex.set_editor_property("max_texture_size", 2048)
    elif kind == "normal":
        tex.set_editor_property("max_texture_size", 2048)
    EAL.save_loaded_asset(tex, False)
    return tex


class Shape:
    """Barva je (r, g, b) nebo (r, g, b, a); a = 0 znamena, ze plocha sviti."""

    def __init__(self, seed=1):
        self.v, self.n, self.c, self.t = [], [], [], []
        self.rnd = random.Random(seed)

    def tri(self, a, b, c, color, outward, normal=None):
        n = cross(sub(c, a), sub(b, a))
        if dot(n, n) < 1e-6:
            return
        n = norm(n)
        if dot(n, outward) < 0:
            b, c, n = c, b, (-n[0], -n[1], -n[2])
        i = len(self.v)
        self.v += (a, b, c)
        self.n += (normal or n,) * 3
        self.c += (color,) * 3
        self.t.append((i, i + 1, i + 2))

    def tube(self, path, color, n=6, jitter=0.0, shade=0.0):
        """path = [(x, y, z, sirka, vyska)], polomery jsou kolme na smer trubky; u svisle je sirka v Y a vyska v X."""
        rings = []
        for i, p in enumerate(path):
            d = norm(sub(path[min(i + 1, len(path) - 1)][:3], path[max(i - 1, 0)][:3]))
            ref = (1.0, 0.0, 0.0) if abs(d[1]) > 0.9 else (0.0, 1.0, 0.0)
            side = norm(tuple(ref[k] - d[k] * dot(ref, d) for k in range(3)))
            up = cross(d, side)
            ring = []
            for k in range(n):
                ang = 2 * math.pi * (k + 0.5) / n
                r = 1.0 + self.rnd.uniform(-jitter, jitter)
                ring.append(tuple(p[j] + side[j] * math.cos(ang) * p[3] * r + up[j] * math.sin(ang) * p[4] * r for j in range(3)))
            rings.append((p[:3], ring, d))
        for (ca, ra, _), (cb, rb, _) in zip(rings, rings[1:]):
            mid = tuple((ca[j] + cb[j]) / 2 for j in range(3))
            for k in range(n):
                a, b, c, d = ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]
                face = tuple((a[j] + b[j] + c[j] + d[j]) / 4 - mid[j] for j in range(3))
                col = self.vary(color, shade)
                self.tri(a, b, c, col, face)
                self.tri(a, c, d, col, face)
        for (center, ring, d), sign in ((rings[0], -1), (rings[-1], 1)):
            for k in range(n):
                self.tri(center, ring[k], ring[(k + 1) % n], color, tuple(sign * x for x in d))
        return self

    def ball(self, center, radii, color, detail=1, jitter=0.0, shade=0.0):
        g = (1 + math.sqrt(5)) / 2
        pts = [norm(p) for p in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
        faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        for _ in range(detail):
            mids, new = {}, []

            def mid(i, j):
                key = (min(i, j), max(i, j))
                if key not in mids:
                    pts.append(norm(tuple((pts[i][k] + pts[j][k]) / 2 for k in range(3))))
                    mids[key] = len(pts) - 1
                return mids[key]

            for a, b, c in faces:
                ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
                new += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            faces = new
        size = [1.0 + self.rnd.uniform(-jitter, jitter) for _ in pts]
        world = [tuple(center[j] + p[j] * radii[j] * s for j in range(3)) for p, s in zip(pts, size)]
        for a, b, c in faces:
            self.tri(world[a], world[b], world[c], self.vary(color, shade), tuple(pts[a][j] + pts[b][j] + pts[c][j] for j in range(3)))
        return self

    def box(self, center, half, color, shade=0.0):
        x, y, z = center
        hx, hy, hz = half
        for axis in range(3):
            for sign in (-1, 1):
                o = [0, 0, 0]
                o[axis] = sign
                u, w = [(1, 2), (0, 2), (0, 1)][axis]
                corners = []
                for su, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    s = [0, 0, 0]
                    s[axis], s[u], s[w] = sign, su, sw
                    corners.append((x + s[0] * hx, y + s[1] * hy, z + s[2] * hz))
                col = self.vary(color, shade)
                self.tri(corners[0], corners[1], corners[2], col, o)
                self.tri(corners[0], corners[2], corners[3], col, o)
        return self

    def vary(self, color, amount):
        k = 1.0 + self.rnd.uniform(-amount, amount)
        return tuple(min(1.0, x * k) for x in color[:3]) + tuple(color[3:])

    def mirror(self, build):
        """Zavola build(+1) a build(-1) pro pravou a levou stranu"""
        build(1)
        build(-1)
        return self


def dynamic(shape):
    b = unreal.GeometryScriptSimpleMeshBuffers()
    b.set_editor_property("vertices", [unreal.Vector(*p) for p in shape.v])
    b.set_editor_property("normals", [unreal.Vector(*p) for p in shape.n])
    b.set_editor_property("vertex_colors", [unreal.LinearColor(*(tuple(c) + (1.0,))[:4]) for c in shape.c])
    b.set_editor_property("triangles", [unreal.IntVector(*t) for t in shape.t])
    # engine odmitne model bez UV, i kdyz je material nepouziva
    b.set_editor_property("uv0", [unreal.Vector2D(p[0] / 100, p[1] / 100) for p in shape.v])
    m = unreal.DynamicMesh()
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(m, b, 0)
    return m


def mesh_asset(shape, path, material, collision=None, exact_collision=False):
    """collision = Shape s jednoduchym tvarem, exact_collision = kolize podle vsech trojuhelniku (teren)"""
    if EAL.does_asset_exist(path):
        # prepsat obsah je mnohem rychlejsi nez smazat a zalozit znovu
        mesh = unreal.load_asset(path)
        o = unreal.GeometryScriptCopyMeshToAssetOptions()
        o.enable_recompute_normals = False
        o.enable_recompute_tangents = False
        o.emit_transaction = False
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dynamic(shape), mesh, o, unreal.GeometryScriptMeshWriteLOD())
        mesh.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=material, material_slot_name="Main")])
        EAL.save_loaded_asset(mesh, False)
        return mesh
    opt = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    opt.enable_recompute_normals = False
    opt.enable_recompute_tangents = False
    opt.enable_collision = exact_collision
    if exact_collision:
        opt.collision_mode = unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    result = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dynamic(shape), path, opt)
    mesh = result[0] if isinstance(result, tuple) else result
    mesh.set_editor_property("generate_mesh_distance_field", False)
    mesh.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=material, material_slot_name="Main")])
    if collision:
        o = unreal.GeometryScriptCollisionFromMeshOptions()
        o.method = unreal.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS
        o.max_convex_hulls_per_mesh = 1
        unreal.GeometryScript_Collision.set_static_mesh_collision_from_mesh(dynamic(collision), mesh, o)
    EAL.save_loaded_asset(mesh, False)
    return mesh


def fresh(name, folder, cls, factory):
    path = f"{folder}/{name}"
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path), False
    return TOOLS.create_asset(name, folder, cls, factory), True


def instance(name, folder, parent, tint):
    inst, _ = fresh(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(inst, parent)
    MEL.set_material_instance_vector_parameter_value(inst, "Tint", unreal.LinearColor(*tint, 1.0))
    EAL.save_loaded_asset(inst, False)
    return inst


def node(mat, cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def custom(mat, code, result, inputs, extra=()):
    e = node(mat, unreal.MaterialExpressionCustom, -400, 0, code=code, output_type=result)
    pins = []
    for name in inputs:
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    e.set_editor_property("inputs", pins)
    outs = []
    for name, kind in extra:
        o = unreal.CustomOutput()
        o.set_editor_property("output_name", name)
        o.set_editor_property("output_type", kind)
        outs.append(o)
    e.set_editor_property("additional_outputs", outs)
    for name, (src, pin) in inputs.items():
        if not MEL.connect_material_expressions(src, pin, e, name):
            out("CHYBA spoj", mat.get_name(), name)
    return e


F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3


def lit_material(name, folder, noise=None):
    """Barva z vrcholu krat Tint, alfa 0 sviti. noise = textura, ktera rozbije jednolitou zem."""
    mat, _ = fresh(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    link = MEL.connect_material_expressions
    vc = node(mat, unreal.MaterialExpressionVertexColor, -1000, 0)
    tint = node(mat, unreal.MaterialExpressionVectorParameter, -800, 150, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1))
    base = node(mat, unreal.MaterialExpressionMultiply, -600, 0)
    link(vc, "", base, "A")
    link(tint, "", base, "B")
    if noise:
        pos = node(mat, unreal.MaterialExpressionWorldPosition, -1400, 400)
        flat = node(mat, unreal.MaterialExpressionComponentMask, -1250, 400, r=True, g=True, b=False, a=False)
        link(pos, "", flat, "")
        total = None
        for i, scale in enumerate((1 / 700.0, 1 / 4300.0)):
            uv = node(mat, unreal.MaterialExpressionMultiply, -1100, 400 + 200 * i, const_b=scale)
            link(flat, "", uv, "A")
            tex = node(mat, unreal.MaterialExpressionTextureSample, -950, 400 + 200 * i, texture=noise)
            link(uv, "", tex, "UVs")
            if total:
                both = node(mat, unreal.MaterialExpressionMultiply, -700, 500)
                link(total, "R", both, "A")
                link(tex, "R", both, "B")
                total = both
            else:
                total = tex
        span = node(mat, unreal.MaterialExpressionLinearInterpolate, -550, 450, const_a=0.55, const_b=1.6)
        link(total, "", span, "Alpha")
        mixed = node(mat, unreal.MaterialExpressionMultiply, -400, 100)
        link(base, "", mixed, "A")
        link(span, "", mixed, "B")
        base = mixed
    else:
        dark = node(mat, unreal.MaterialExpressionOneMinus, -800, 350)
        link(vc, "A", dark, "")
        power = node(mat, unreal.MaterialExpressionMultiply, -600, 350, const_b=8.0)
        link(dark, "", power, "A")
        glow = node(mat, unreal.MaterialExpressionMultiply, -400, 300)
        link(vc, "", glow, "A")
        link(power, "", glow, "B")
        MEL.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for i, (value, prop) in enumerate(((0.9, unreal.MaterialProperty.MP_ROUGHNESS), (0.15, unreal.MaterialProperty.MP_SPECULAR))):
        MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 500 + 80 * i, r=value), "", prop)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    return mat


def bp(path, **props):
    b = unreal.load_asset(path)
    o = unreal.get_default_object(b.generated_class())
    for k, v in props.items():
        o.set_editor_property(k, v)
    unreal.BlueprintEditorLibrary.compile_blueprint(b)
    out("saved", b.get_name(), EAL.save_loaded_asset(b, False))
    return unreal.get_default_object(b.generated_class())


def ref(asset):
    """Odkaz na asset, jak ho ceka tabulka v JSON"""
    return f"{asset.get_class().get_path_name()}'{asset.get_path_name()}'" if asset else "None"
