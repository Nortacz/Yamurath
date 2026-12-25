"""Naimportuje prirodu z Poly Haven (CC0) a japonske stavby z prepare_japan.py do /Game/Metin/Nature. Co uz existuje, znovu neimportuje."""
import glob
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lowpoly import *  # noqa: E402,F403

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "PolyHaven")
DST = "/Game/Metin/Nature"
READY = os.path.join(os.path.dirname(SRC), "Prevedeno")
BUILDINGS = dict(dum=70000, hostinec=80000)  # ostatni uz jsou zjednodusene, sem patri pocet trojuhelniku zblizka
# skeny v plne podobe: Unreal je do dalky ubira po stupnich (podil trojuhelniku, velikost na obrazovce)
SCANS = dict(hrad=[(1.0, 1.0), (0.45, 0.45), (0.14, 0.2), (0.04, 0.08)], svatyne=[(1.0, 1.0), (0.5, 0.3), (0.15, 0.1)], pagoda=[(1.0, 1.0), (0.42, 0.32), (0.12, 0.1)])
# opakovatelne povrchy staveb z draw_castle.py: textura, nasobek barvy (stejny jako TINT v prepare_japan.py), vlastnosti; Wet = jak moc se po desti leskne shora
LOOKS = dict(tram=("tram", (0.30, 0.20, 0.14), dict(Rough=0.62, Wet=0.35)), prkno=("tram", (0.58, 0.38, 0.25), dict(Rough=0.6, Wet=0.5)), lak=("lak", (1, 1, 1), dict(Rough=0.36, Wet=0.6)),
             zlato=("zlato", (1, 1, 1), dict(Rough=0.30, Metal=1.0)), zelezo=("keramika", (0.25, 0.25, 0.28), dict(Rough=0.45, Metal=0.6)), papir=("papir", (1, 1, 1), dict(Rough=0.8, Lamp=0.45)),
             kvadr=("kvadr", (0.62, 0.62, 0.62), dict(Rough=0.8, Wet=0.6)), keramika=("keramika", (0.36, 0.385, 0.43), dict(Rough=0.45, Wet=0.9)), dlazba=("kvadr", (0.34, 0.33, 0.32), dict(Rough=0.55, Wet=0.9)), zelen=("tram", (0.20, 0.55, 0.36), dict(Rough=0.5)), lano=("lano", (1, 1, 1), dict(Rough=0.9)),
             hlina=("hrad1", (0.72, 0.50, 0.34), dict(Rough=0.9)), hrad0=("hrad0", (0.55, 0.57, 0.61), dict(Rough=0.55, Wet=0.9)), hrad1=("hrad1", (0.86, 0.86, 0.86), dict(Rough=0.9, Wet=0.1)), hrad2=("hrad2", (1, 1, 1), dict(Rough=0.75, Wet=0.4)), hrad3=("hrad3", (1, 1, 1), dict(Rough=0.85, Wet=0.6)))
# listi bambusu se do dalky jen proredi, drobne kusy staci hrube
STEPS = dict(bambus=[(0.85, 1.0), (0.34, 0.65), (0.13, 0.33), (0.05, 0.13)])
GROUND = ("leafy_grass", "forest_ground_04", "rocky_trail", "cliff_side")


unreal.load_module("StaticMeshEditor")
SMES = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.get_default_object(unreal.StaticMeshEditorSubsystem)


def recenter(mesh):
    """Autor ma kusy rozlozene vedle sebe; kazdy potrebuje pocatek uprostred spodku"""
    m = unreal.DynamicMesh()
    unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh, m, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    b = mesh.get_bounding_box()
    unreal.GeometryScript_MeshTransforms.translate_mesh(m, unreal.Vector(-(b.min.x + b.max.x) / 2, -(b.min.y + b.max.y) / 2, -b.min.z))
    o = unreal.GeometryScriptCopyMeshToAssetOptions()
    o.enable_recompute_normals = o.enable_recompute_tangents = o.emit_transaction = False
    unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(m, mesh, o, unreal.GeometryScriptMeshWriteLOD())
    return m


def reduce(mesh, shape, count=4000, building=False, steps=None):
    """Kameny ze skeneru maji desitky tisic trojuhelniku; na hru staci 4000 zblizka a mene v dalce"""
    k = min(1.0, count / mesh.get_num_triangles(0))
    steps = steps or [(k, 1.0), (0.35, 0.22), (0.08, 0.07)]  # dalsi stupne se pocitaji z uz zjednoduseneho prvniho
    SMES.set_lods(mesh, unreal.EditorScriptingMeshReductionOptions(False, [unreal.EditorScriptingMeshReductionSettings(p, size) for p, size in steps]))
    if building:
        # obalka by zahradila i misto pod strechou a pruchod branou, narazi se proto do skutecneho tvaru
        mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        mesh.set_editor_property("lod_for_collision", 1)
        return
    o = unreal.GeometryScriptCollisionFromMeshOptions()
    o.method = unreal.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS
    o.max_convex_hulls_per_mesh = 1
    o.emit_transaction = False
    unreal.GeometryScript_Collision.set_static_mesh_collision_from_mesh(shape, mesh, o)


def meshes(asset, solid, building=False):
    folder = f"{DST}/{asset}"
    found = [unreal.load_asset(p) for p in EAL.list_assets(folder, False)] if EAL.does_directory_exist(folder) else []
    found = [m for m in found if isinstance(m, unreal.StaticMesh)]
    if not found:
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH, automated_import_should_detect_type=False).items():
            ui.set_editor_property(k, v)
        data = ui.static_mesh_import_data
        # stavby jsou v metrech
        # bez transform_vertex_to_absolute se ztrati meritko 100 ulozene v hierarchii a trava zmizi jako degenerovana
        for k, v in dict(combine_meshes=False, transform_vertex_to_absolute=True, auto_generate_collision=False, generate_lightmap_u_vs=False, import_uniform_scale=100.0 if building else 1.0).items():
            data.set_editor_property(k, v)
        paths = run_import(f"{READY}/{asset}.fbx" if building else f"{SRC}/{asset}/{asset}_2k.fbx", folder, "", ui)
        found = [m for m in map(unreal.load_asset, paths) if isinstance(m, unreal.StaticMesh)]
        for m in found:
            shape = None if asset in SCANS else recenter(m)
            if solid:
                reduce(m, shape, BUILDINGS.get(asset, 60000) if building else 4000, building, SCANS.get(asset) or STEPS.get(asset))
            m.set_editor_property("generate_mesh_distance_field", False)
            EAL.save_loaded_asset(m, False)
    for m in sorted(found, key=lambda m: m.get_name()):
        b = m.get_bounding_box()
        out(asset, m.get_name(), "trojuhelniku", *(m.get_num_triangles(i) for i in range(m.get_num_lods())), "od", *(round(v) for v in b.min.to_tuple()), "do", *(round(v) for v in b.max.to_tuple()))
    return found


# JEN=svatyne,pagoda: jen vybrane stavby a povrchy z LOOKS, zbytek prirody zustane, jak je (rychla uprava)
JEN = [n for n in os.environ.get("JEN", "").split(",") if n]
for g in () if JEN else GROUND:
    texture(f"{SRC}/{g}/{g}_diff_2k.jpg", f"T_{g}_D", "color")
    texture(f"{SRC}/{g}/{g}_nor_dx_2k.jpg", f"T_{g}_N", "normal")
HOUSES = [h for h in (os.path.basename(f)[:-4] for f in sorted(glob.glob(f"{READY}/*.fbx"))) if not JEN or h in JEN]
for h in HOUSES + sorted({t for t, _, _ in LOOKS.values()}) + ["drevo"]:
    for short, kind in (("D", "color"), ("N", "normal")):
        for f in glob.glob(f"{READY}/T_{h}_{short}.*"):
            texture(f, f"T_{h}_{short}", kind)
# z make_textures.py
for short, kind in (("D", "color"), ("N", "normal")):
    texture(f"{READY}/T_dlazba_{short}.png", f"T_dlazba_{short}", kind)
texture(f"{READY}/T_mraky.png", "T_mraky", "masks")
# z make_mountains.py
for short, kind in (("D", "color"), ("N", "normal")):
    texture(f"{READY}/Hory/T_hory_{short}.png", f"T_hory_{short}", kind)
ASSETS = [] if JEN else [os.path.basename(f)[:-7] for f in sorted(glob.glob(f"{SRC}/*/*_2k.fbx"))]
for a in ASSETS:
    for suffix, kind, short in (("diff", "color", "D"), ("nor_gl", "normal", "N"), ("alpha", "alpha", "A")):
        for f in glob.glob(f"{SRC}/{a}/textures/{a}_{suffix}_2k.*"):
            texture(f, f"T_{a}_{short}", kind)

# --- materialy ----------------------------------------------------------------------
P = unreal.MaterialProperty
link = MEL.connect_material_expressions


def begin(name):
    mat, _ = fresh(name, DST, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    return mat


def finish(mat):
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    return mat


PETALS = """
// okvetni listky: v kazde bunce 15 cm nejvys jeden, ve dvou posunutych vrstvach; z dalky splynou do nadechu barvy
float petal = 0;
for (int i = 0; i < 2; i++)
{
	float2 u = (Q + i * float2(7.3, 3.1)) / 15.0, cell = floor(u) + i * 517.0;
	float4 r = frac(sin(float4(dot(cell, float2(127.1, 311.7)), dot(cell, float2(269.5, 183.3)), dot(cell, float2(419.2, 371.9)), dot(cell, float2(37.7, 91.3)))) * 43758.5453);
	float2 o = frac(u) - 0.5 - (r.xy - 0.5) * 0.6, e;
	sincos(r.z * 6.283, e.x, e.y);
	o = float2(dot(o, e), dot(o, float2(-e.y, e.x)) * 1.6);
	float blur = fwidth(u.x) + fwidth(u.y);
	petal = max(petal, step(r.w + 0.0005, Cover) * lerp(smoothstep(0.15 + blur, 0.13 - blur * 0.5, length(o)), 0.05, saturate(blur * 2.5 - 0.3)));
}
"""
GROUND_CODE = """
// vahy ve vrcholech: R cesta, G lesni puda, B skala, zbytek trava; A = spalena zem u tabora
float3 n = normalize(WN);
// vlastni kod si musi o ostrejsi stupen textury rict sam, jinak je zem pri vyhlazovani rozmazana
float sharp = View.MaterialTextureMipBias - 0.4;
float2 uv = WP.xy / 340.0;
float3 g = lerp(GD.SampleBias(GDSampler, uv, sharp).rgb, GD.SampleBias(GDSampler, uv * 0.19, sharp).rgb, 0.45);
float3 f = FD.SampleBias(FDSampler, uv * 1.1, sharp).rgb;
float3 p = lerp(PD.SampleBias(PDSampler, uv * 1.2, sharp).rgb, PD.SampleBias(PDSampler, uv * 0.23, sharp).rgb, 0.4);
// zvlnene vrstvy, aby se textura na vysoke stene neopakovala v rovnych pruzich
float bend = 260 * sin(WP.x / 1900.0 + sin(WP.y / 1300.0)) + 190 * sin(WP.y / 1500.0);
float2 cx = float2(WP.y, bend - WP.z) / 1500.0, cy = float2(WP.x, bend - WP.z) / 1500.0;
float2 sw = n.xy * n.xy + 0.0001;
sw /= sw.x + sw.y;
// druha, ctyrikrat vetsi vrstva rozbije opakovani na vysokych stenach
float3 c = lerp(CD.SampleBias(CDSampler, cx, sharp).rgb * sw.x + CD.SampleBias(CDSampler, cy, sharp).rgb * sw.y, CD.SampleBias(CDSampler, cx * float2(0.27, 0.21) + 0.37, sharp).rgb * sw.x + CD.SampleBias(CDSampler, cy * float2(0.27, 0.21) + 0.37, sharp).rgb * sw.y, 0.5);
float3 L = float3(0.3, 0.59, 0.11);
// zelenejsi trava a mech, seda skala misto pouste
g *= float3(0.235, 0.40, 0.27);
f *= float3(0.60, 0.74, 0.55);
p *= float3(0.74, 0.70, 0.63);
// dlazba jen tam, kde se zije: vesnice, nadvori hradu, osada a chram; svetle kameny vystupuji z hliny, spary zarustaji
float2 M = WP.xy * 0.01;
float home = max(max(smoothstep(40, 31, distance(M, float2(0, -200))), smoothstep(21, 15, distance(M, float2(124.2, -43.2)))), max(max(smoothstep(15, 10, distance(M, float2(-222, -190))), smoothstep(40, 32, distance(M, float2(84, -196)))), smoothstep(20, 14, distance(M, float2(-62, 318)))));
float3 s4 = SD.SampleBias(SDSampler, WP.xy / 400.0, sharp).rgb;
float pave = saturate((VC.r * home * 1.7 - 0.62 + 1.5 * (dot(s4, L) - 0.10)) * 5);
p = lerp(p, s4 * 1.12, pave);
c = lerp(dot(c, L), c, 0.12) * lerp(float3(0.80, 0.88, 0.92), float3(0.40, 0.62, 0.30), saturate(n.z * 2.2 - 0.9));
float4 w = saturate(float4(1 - dot(VC, float3(1, 1, 1)), VC.g, VC.r, VC.b));
// skreti tabor a dno soutesky: trava rozdupana na hlinu; skaly misty obrusta mech a trava
float big = MT.SampleBias(MTSampler, WP.xy / 2600.0 + WP.z / 4100.0, sharp).r;
float mud = max(smoothstep(47, 30, distance(M, float2(10, 185))) * smoothstep(0.25, 0.5, big + 0.12), smoothstep(41, 31, distance(M, float2(290, 100))) * lerp(0.7, 1, big));
w = lerp(w, float4(0.10, 0.22, 0.85, w.w), mud * 0.85 * (1 - w.w));
float moss = w.w * smoothstep(0.42, 0.62, big) * smoothstep(0.25, 0.75, n.z);
w = float4(w.x + moss * 0.75, w.yz, w.w - moss * 0.75);
// dno jezera a potoka jsou mokre kameny
float bed = smoothstep(4, -34, WP.z) * max(step(distance(M, float2(-270, -205)), 45), step(M.x, -285) * step(abs(M.y + 194), 20));
w = lerp(w, float4(0, 0, 1, 0), bed);
// svetlejsi mista textury (kameny, stebla) prorustaji do sousedni vrstvy
float4 h = w + 1.2 * float4(dot(g, L), dot(f, L), dot(p, L), dot(c, L)) * step(0.02, w);
float4 b = max(h - max(max(h.x, h.y), max(h.z, h.w)) + 0.22, 0);
b /= dot(b, 1);
float m = MT.SampleBias(MTSampler, WP.xy / 5200.0, sharp).r * MT.SampleBias(MTSampler, WP.xy / 23000.0, sharp).r;
float2 t = (UnpackNormalMap(GN.SampleBias(GNSampler, uv, sharp)).xy * b.x + UnpackNormalMap(FN.SampleBias(FNSampler, uv * 1.1, sharp)).xy * b.y + lerp(UnpackNormalMap(PN.SampleBias(PNSampler, uv * 1.2, sharp)).xy, UnpackNormalMap(SN.SampleBias(SNSampler, WP.xy / 400.0, sharp)).xy, pave) * b.z);
float2 s = UnpackNormalMap(CN.SampleBias(CNSampler, cx, sharp)).xy * sw.x * b.w;
float2 r = UnpackNormalMap(CN.SampleBias(CNSampler, cy, sharp)).xy * sw.y * b.w;
Normal = normalize(n + float3(t.x + r.x, t.y + s.x, -s.y - r.y));
Rough = dot(b, float4(0.85, 0.9, lerp(0.88, 0.56 + 0.8 * dot(s4, L), pave), 0.8));
float3 col = g * b.x + f * b.y + p * b.z + c * b.w;
// uplne spalena zem kolem lavy je popel, spaleniste v tabore jen ztmavne
col = lerp(col, dot(col, L) * float3(0.52, 0.41, 0.37), smoothstep(0.55, 0.92, 1 - VA));
col *= lerp(0.62, 1.3, saturate(m * 1.6)) * lerp(0.45, 1.0, VA) * (1 - 0.3 * bed);
// po desti: voda stoji v prohlubnich cesty a ve sparach dlazby, vyssi kameny z ni koukaji; kolem louzi je zem tmava a leskla
float basin = MT.SampleLevel(MTSampler, WP.xy / 2300.0 + 0.37, 4).r + 0.10 * (MT.SampleBias(MTSampler, WP.xy / 410.0, sharp).r - 0.5);
float stand = saturate(b.z * 1.5 - 0.25) * smoothstep(0.955, 0.992, n.z) * (1 - bed) * smoothstep(0.5, 0.9, VA);
float level = (basin - lerp(0.52, 0.43, pave)) * 2.6 - 0.8 * dot(p, L);
float pool = smoothstep(0.0, 0.07, level) * stand, damp = smoothstep(-0.45, 0.0, level) * stand;
col *= lerp(1, 0.62, damp) * lerp(1, 0.55, pool);
Rough = lerp(lerp(Rough, Rough * 0.62, damp), 0.03, pool);
Normal = normalize(lerp(Normal, n, pool * 0.97));
Glow = 0;
float ash = smoothstep(0.62, 0.90, 1 - VA) * smoothstep(84, 66, distance(M, float2(255, 290)));
[branch] if (ash > 0.01)
{
	// zhave pukliny: hrany bunek s pokroucenymi souradnicemi, dal od lavy vyhasinaji
	float2 q = M / 4.4 + 0.35 * sin(M.yx * 0.83 + 1.3 * sin(M * 0.37)) + 0.09 * sin(M.yx * 3.7), ci = floor(q), cf = q - ci;
	float d1 = 9, d2 = 9;
	for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++)
	{
		float2 c0 = ci + float2(i, j), o0 = float2(i, j) + 0.5 + 0.42 * sin(6.2831 * frac(sin(float2(dot(c0, float2(127.1, 311.7)), dot(c0, float2(269.5, 183.3)))) * 43758.5453)) - cf;
		float d0 = dot(o0, o0);
		if (d0 < d1) { d2 = d1; d1 = d0; } else d2 = min(d2, d0);
	}
	float edge = sqrt(d2) - sqrt(d1), hot = ash * smoothstep(0.40, 0.72, big + 0.25 * sin(View.GameTime * 0.5 + M.x * 0.2 + M.y * 0.13) * 0.4);
	col *= 1 - 0.65 * ash * smoothstep(0.22, 0.02, edge);
	Glow = (float3(1.0, 0.13, 0.01) * smoothstep(0.13, 0.02, edge) * 1.6 + float3(1.0, 0.45, 0.06) * smoothstep(0.055, 0.0, edge) * 5) * hot;
}
float2 Q = WP.xy;
float Cover = 0.5 * smoothstep(0.48, 0.74, MT.SampleBias(MTSampler, WP.xy / 3100.0, sharp).r) * (0.25 + 0.75 * smoothstep(75, 45, distance(M, float2(0, -200)))) * smoothstep(0.8, 0.95, VA) * saturate(1 - 2 * b.w);
""" + PETALS + """
return lerp(col, float3(0.80, 0.34, 0.45), petal * 0.9);
"""


def ground_material():
    mat = begin("M_Ground")
    mat.set_editor_property("tangent_space_normal", False)
    pins = {}
    vc = node(mat, unreal.MaterialExpressionVertexColor, -1200, -200)
    pins["WP"] = (node(mat, unreal.MaterialExpressionWorldPosition, -1200, -400), "")
    pins["WN"] = (node(mat, unreal.MaterialExpressionVertexNormalWS, -1200, -300), "")
    pins["VC"] = (vc, "")
    pins["VA"] = (vc, "A")
    normal_type, color_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
    for i, (short, g) in enumerate(zip("GFPC", GROUND)):
        for j, (kind, sampler) in enumerate((("D", color_type), ("N", normal_type))):
            tex = unreal.load_asset(f"{DST}/Textures/T_{g}_{kind}")
            pins[short + kind] = (node(mat, unreal.MaterialExpressionTextureObject, -900, 200 * i + 100 * j, texture=tex, sampler_type=sampler), "")
    for j, (kind, sampler) in enumerate((("D", color_type), ("N", normal_type))):
        pins["S" + kind] = (node(mat, unreal.MaterialExpressionTextureObject, -900, 1000 + 100 * j, texture=unreal.load_asset(f"{DST}/Textures/T_dlazba_{kind}"), sampler_type=sampler), "")
    macro = unreal.load_asset("/Engine/EngineMaterials/T_Default_MacroVariation")
    pins["MT"] = (node(mat, unreal.MaterialExpressionTextureObject, -900, 900, texture=macro), "")
    e = custom(mat, GROUND_CODE, F3, pins, (("Normal", F3), ("Rough", F1), ("Glow", F3)))
    ok = [MEL.connect_material_property(e, "", P.MP_BASE_COLOR), MEL.connect_material_property(e, "Normal", P.MP_NORMAL), MEL.connect_material_property(e, "Rough", P.MP_ROUGHNESS), MEL.connect_material_property(e, "Glow", P.MP_EMISSIVE_COLOR)]
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 500, r=0.25), "", P.MP_SPECULAR)
    out("M_Ground", ok)
    return finish(mat)


GRAIN = """
// zrno dreva podle osy, do ktere plocha kouka; bez vlastni textury by puvodni barva byla zblizka rozmazana
float3 a = abs(N);
float2 uv = (a.z > a.x && a.z > a.y ? P.xy : a.x > a.y ? P.yz : P.xz) / 140.0;
float3 t = NT.Sample(NTSampler, uv).xyz;
float2 b = float2(t.x, t.y) * 2 - 1;
float3 o = a.z > a.x && a.z > a.y ? float3(b.x, -b.y, 0) : a.x > a.y ? float3(0, b.x, -b.y) : float3(b.x, 0, -b.y);
"""


WET = """
// ohlazena svetla mista se lesknou, spary jsou matne; plochy otocene k nebi jsou po desti tmavsi a leskle. Wet 0 = postavy a latky, tem zustava jeden lesk
float top = smoothstep(0.35, 0.9, N.z) * W;
float shine = clamp(R * lerp(1, lerp(1.2, 0.72, saturate(dot(C, float3(0.3, 0.59, 0.11)) * 2.6)), saturate(W * 4)), 0.12, 1.0) * lerp(1, 0.55, top);
"""


def object_material(name="M_Object", wind=False, detail=False):
    """Kameny, parezy a stavby: barva a normala; Glow rozsviti jen sytou cervenou (trhliny v kameni Metin), Lamp svetly papir lampionu, Rough = lesk; detail = pres model se polozi jeste jemna textura dreva nebo kamene, aby nebyl zblizka rozmazany"""
    mat = begin(name)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    d = node(mat, unreal.MaterialExpressionTextureSampleParameter2D, -900, 0, parameter_name="Color", texture=unreal.load_asset(f"{DST}/Textures/T_boulder_01_D"))
    n = node(mat, unreal.MaterialExpressionTextureSampleParameter2D, -900, 300, parameter_name="Normal", texture=unreal.load_asset(f"{DST}/Textures/T_boulder_01_N"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    tint = node(mat, unreal.MaterialExpressionVectorParameter, -900, 600, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1))
    mul = node(mat, unreal.MaterialExpressionMultiply, -500, 0)
    link(d, "RGB", mul, "A")
    link(tint, "", mul, "B")
    n = (n, "RGB")
    if detail:
        mat.set_editor_property("tangent_space_normal", False)
        up = node(mat, unreal.MaterialExpressionTransform, -900, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
        link(node(mat, unreal.MaterialExpressionVertexNormalWS, -1100, 300), "", up, "")
        fine = lambda short, kind: (node(mat, unreal.MaterialExpressionTextureObjectParameter, -1100, 500, parameter_name=f"Detail{short}", texture=unreal.load_asset(f"{DST}/Textures/T_drevo_{short}"), sampler_type=kind), "")
        # brana ma sest sloupu a na nich jdou leta dreva svisle, na tramech podel nich
        grain = GRAIN.replace("float3 t =", "float2 leg = abs(float2(abs(P.x) - 157, abs(abs(P.y) - 78) - 78));\nbool post = S > 0.5 && max(leg.x, leg.y) < 48 && P.z < 530 && a.z < 0.7;\nuv = post ? uv.yx : uv;\nfloat3 t =").replace("float3 o =", "b = post ? b.yx : b;\nfloat3 o =")
        place = node(mat, unreal.MaterialExpressionLocalPosition, -1100, 700, local_origin=unreal.LocalPositionOrigin.INSTANCE)
        pins = {"N": (up, ""), "P": (place, ""), "NT": fine("N", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL), "S": (node(mat, unreal.MaterialExpressionScalarParameter, -1100, 800, parameter_name="Posts", default_value=0.0), "")}
        mul = custom(mat, grain + "return C * lerp(1, clamp(dot(DT.Sample(DTSampler, uv).rgb, float3(0.3, 0.59, 0.11)) * G, 0.25, 1.9), 0.6);", F3, {**pins, "C": (mul, ""), "DT": fine("D", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
                     "G": (node(mat, unreal.MaterialExpressionScalarParameter, -900, 650, parameter_name="DetailGain", default_value=4.4), "")})
        bump = node(mat, unreal.MaterialExpressionTransform, -300, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        link(custom(mat, grain + "return o;", F3, pins), "", bump, "")
        base = node(mat, unreal.MaterialExpressionTransform, -300, 400, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_TANGENT, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        link(n[0], "RGB", base, "")
        n = (custom(mat, "return normalize(B + O * 0.5);", F3, {"B": (base, ""), "O": (bump, "")}), "")
    rough = node(mat, unreal.MaterialExpressionScalarParameter, -900, 700, parameter_name="Rough", default_value=0.82)
    wet = {"C": (mul, ""), "R": (rough, ""), "N": (node(mat, unreal.MaterialExpressionPixelNormalWS, -900, 1000), ""), "W": (node(mat, unreal.MaterialExpressionScalarParameter, -900, 750, parameter_name="Wet", default_value=0.0), "")}
    MEL.connect_material_property(custom(mat, WET + "return C * lerp(1, 0.72, top);", F3, wet), "", P.MP_BASE_COLOR)
    MEL.connect_material_property(custom(mat, WET + "return shine;", F1, wet), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(*n, P.MP_NORMAL)
    glow = node(mat, unreal.MaterialExpressionScalarParameter, -900, 800, parameter_name="Glow", default_value=0.0)
    lamp = node(mat, unreal.MaterialExpressionScalarParameter, -900, 900, parameter_name="Lamp", default_value=0.0)
    code = """return C * saturate((C.r - 2.5 * C.g) * 4 - 0.3) * G * (0.75 + 0.25 * sin(View.GameTime * 2.2))
 + float3(1.0, 0.42, 0.12) * smoothstep(0.36, 0.5, C.b) * L * (0.92 + 0.08 * sin(View.GameTime * 7.0));"""
    MEL.connect_material_property(custom(mat, code, F3, {"C": (d, "RGB"), "G": (glow, ""), "L": (lamp, "")}), "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 600, r=0.5), "", P.MP_SPECULAR)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionScalarParameter, -300, 700, parameter_name="Metal", default_value=0.0), "", P.MP_METALLIC)
    if wind:
        # Rope 0 = praporek: tyc stoji, latka se vlni tim vic, cim je od ni dal; 1 = girlanda: lampiony se houpou na provaze
        code = """float t = View.GameTime + dot(WP.xy, float2(0.0031, 0.0017)), gust = 0.6 + 0.4 * sin(t * 0.43);
float k = saturate((LP.x + 26) / 58) * saturate((356 - LP.z) / 50) * saturate((LP.z - 110) / 10);
float flag = (sin(t * 4.3 - LP.x * 0.075 + LP.z * 0.017) * 7 + sin(t * 2.1 + LP.z * 0.011) * 9) * k * gust;
float hang = saturate((272 + 62 * pow(LP.x / 350, 2) - LP.z + 12) / 90) * step(abs(LP.x), 325) * step(150, LP.z);
float swing = (sin(t * 1.7 + LP.x * 0.012) * 13 + 5) * hang * gust;
return float3(0, lerp(flag, swing, R), 0);"""
        pins = {"LP": (node(mat, unreal.MaterialExpressionLocalPosition, -900, 1100, local_origin=unreal.LocalPositionOrigin.INSTANCE), ""), "WP": (node(mat, unreal.MaterialExpressionActorPositionWS, -900, 1200), ""), "R": (node(mat, unreal.MaterialExpressionScalarParameter, -900, 1300, parameter_name="Rope", default_value=0.0), "")}
        world = node(mat, unreal.MaterialExpressionTransform, -200, 1100, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        link(custom(mat, code, F3, pins), "", world, "")
        MEL.connect_material_property(world, "", P.MP_WORLD_POSITION_OFFSET)
    return finish(mat)


def step_material():
    """Kamenne schody: fotka skaly podle polohy ve svete, takze kazdy stupen je jiny; mezi stupni je tma a mech, nahore mokro"""
    mat = begin("M_Schody")
    mat.set_editor_property("tangent_space_normal", False)
    look = lambda short, kind: (node(mat, unreal.MaterialExpressionTextureObject, -1100, 500, texture=unreal.load_asset(f"{DST}/Textures/T_boulder_01_{short}"), sampler_type=kind), "")
    pins = {"N": (node(mat, unreal.MaterialExpressionVertexNormalWS, -1100, 300), ""), "P": (node(mat, unreal.MaterialExpressionWorldPosition, -1100, 700), ""), "R": (node(mat, unreal.MaterialExpressionPerInstanceRandom, -1100, 800), ""),
            "L": (node(mat, unreal.MaterialExpressionLocalPosition, -1100, 900, local_origin=unreal.LocalPositionOrigin.INSTANCE), "")}
    turn = GRAIN.replace("/ 140.0;", "/ 190.0 + floor(R * 7) * float2(0.31, 0.17);")
    color, bumps = look("D", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), look("N", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    e = custom(mat, turn + """float3 c = DT.Sample(DTSampler, uv).rgb; float g = dot(c, float3(0.3, 0.59, 0.11));
float edge = max(abs(L.x), abs(L.y)) / 50, seam = smoothstep(0.78, 1.0, edge);
c = lerp(g.xxx * float3(1.02, 1.0, 0.94), c, 0.3) * lerp(0.95, 1.75, R) * lerp(1, 0.45, seam);
c = lerp(c, float3(0.030, 0.050, 0.014) * (0.6 + 6 * g), seam * smoothstep(0.35, 0.8, frac(R * 5.7)) * 0.8);
Rough = lerp(0.9, 0.42, saturate(a.z * 1.6 - 0.6) * (1 - seam));
return c * lerp(1, 0.8, saturate(a.z * 2 - 1));""", F3, {**pins, "NT": bumps, "DT": color}, (("Rough", F1),))
    MEL.connect_material_property(e, "", P.MP_BASE_COLOR)
    MEL.connect_material_property(e, "Rough", P.MP_ROUGHNESS)
    MEL.connect_material_property(custom(mat, turn + "return normalize(N + o * 0.9);", F3, {**pins, "NT": bumps}), "", P.MP_NORMAL)
    return finish(mat)


def hero_collection():
    """Kde stoji hrdina (xyz) a jak rychle jde (w); plni to ACombatCharacter::Tick, cte trava a voda"""
    path = f"{DST}/MPC_Hrdina"
    c = unreal.load_asset(path) if EAL.does_asset_exist(path) else TOOLS.create_asset("MPC_Hrdina", DST, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    if not c.get_editor_property("vector_parameters"):
        v = unreal.CollectionVectorParameter()
        v.set_editor_property("parameter_name", "Hero")
        v.set_editor_property("default_value", unreal.LinearColor(0, 0, -1e6, 0))
        c.set_editor_property("vector_parameters", [v])
        EAL.save_loaded_asset(c, False)
    return c


def hero_pin(mat, x, y):
    n = node(mat, unreal.MaterialExpressionCollectionParameter, x, y, collection=unreal.load_asset(f"{DST}/MPC_Hrdina"), parameter_name="Hero")
    return n, ""


def water_material(name="M_Water", creek=False):
    """Hladina: vlny v poryvech vetru a kruhy kolem hrdiny, u brehu pena a na dne svetelna sit od slunce, v hloubce zelena; zrcadli okoli a plavou na ni okvetni listky. creek = potok od vodopadu, tece ve smeru +X a peni kolem paty vodopadu, viz FALL v make_world.py"""
    mat = begin(name)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
    pos = (node(mat, unreal.MaterialExpressionWorldPosition, -900, 0), "")
    move = "float2 go = View.GameTime * float2(1.15, -0.1);" if creek else "float2 go = 0;"
    code = move + """float2 p = W.xy * 0.01 - go, g = 0; float t = View.GameTime;
float gust = 0.30 + 0.70 * smoothstep(-0.5, 0.8, sin(p.x * 0.11 + t * 0.23 + 1.7 * sin(p.y * 0.07 - t * 0.11)) * sin(p.y * 0.13 - t * 0.19 + sin(p.x * 0.05)));
float far = length(fwidth(p));
for (int i = 0; i < 10; i++) { float a = i * 2.4 + 0.7; float2 d = float2(cos(a), sin(a)); float f = 0.9 + i * 1.5; g += d * cos(dot(p, d) * f + t * (0.8 + 0.34 * i) + 1.7 * sin(dot(p, float2(-d.y, d.x)) * 0.6 + i)) * (0.013 + 0.011 * gust) * saturate(1.4 - far * f * 0.5); }
// kdyz hrdina brodi, jdou od nej kruhy
float2 away = p + go - Hero.xy * 0.01; float r = length(away) + 0.001;
g += away / r * sin(r * 13 - t * 9) * exp(-r * 0.85) * smoothstep(0.15, 0.5, r) * 0.22 * saturate(Hero.w / 250) * step(Hero.z, W.z);
return normalize(float3(g, 1));"""
    MEL.connect_material_property(custom(mat, code, F3, {"W": pos, "Hero": hero_pin(mat, -900, 100)}), "", P.MP_NORMAL)
    # hloubka pod hladinou v cm a bod na dne
    under = "float ratio = SD / max(PD, 1); float3 bottom = Cam + (W - Cam) * ratio; float deep = max(W.z - bottom.z, 0);"
    pins = {"W": pos, "Cam": (node(mat, unreal.MaterialExpressionCameraPositionWS, -900, 200), ""), "SD": (node(mat, unreal.MaterialExpressionSceneDepthWithoutWater, -900, 300), ""), "PD": (node(mat, unreal.MaterialExpressionPixelDepth, -900, 400), "")}
    rapid = "Foam = max(Foam, saturate(smoothstep(5.2, 1.2, distance(W.xy * 0.01, float2(-355.6, -190))) * 1.5 - lace * 0.8) + saturate(0.22 * smoothstep(0.55, 1.0, sin(u.x * 2.1 + 2 * sin(u.y * 3.1)) * sin(u.y * 7.7 + 1.4 * sin(u.x * 1.1))) - lace * 0.25));" if creek else ""
    cover = custom(mat, under + move + """float2 Q = W.xy + View.GameTime * float2(2.2, 1.3) + 9 * sin(W.yx * 0.011 + View.GameTime * 0.13); float Cover = 0.16 * smoothstep(0.3, 0.9, 0.5 + 0.5 * sin(W.x * 0.009 + 1.3 * sin(W.y * 0.012)));""" + PETALS + """
float2 u = W.xy * 0.01 - go; float t = View.GameTime;
float lace = abs(sin(u.x * 7.1 + 2.1 * sin(u.y * 5.3 + t * 0.6)) * sin(u.y * 6.7 + 1.9 * sin(u.x * 4.9 - t * 0.5)));
// pena dobiha ke brehu ve vlnkach a zase mizi
float edge = saturate(1 - deep / 20), roll = 0.5 + 0.5 * sin(deep * 0.36 + t * 1.3 + 1.5 * sin(u.x * 0.9) + 1.5 * sin(u.y * 1.1));
Foam = saturate(edge * edge * 0.55 + edge * roll * roll * 0.9 - lace * 1.1) * smoothstep(0.0, 4.0, deep) * 0.55 * lerp(1, 0.25, saturate((PD - 900) / 2400));
""" + rapid + "return max(petal, Foam);", F1, pins, (("Foam", F1),))
    MEL.connect_material_property(cover, "", P.MP_OPACITY)
    MEL.connect_material_property(custom(mat, "return lerp(float3(0.86, 0.45, 0.54), float3(0.80, 0.86, 0.86), saturate(F * 6));", F3, {"F": (cover, "Foam")}), "", P.MP_BASE_COLOR)
    MEL.connect_material_property(custom(mat, "return lerp(0.05, 0.6, saturate(F * 2));", F1, {"F": (cover, "Foam")}), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 600, r=0.255), "", P.MP_SPECULAR)
    volume = node(mat, unreal.MaterialExpressionSingleLayerWaterMaterialOutput, 0, 700)
    # na centimetr hloubky
    for pin, c in (("ScatteringCoefficients", (0.0002, 0.0004, 0.0005) if creek else (0.0005, 0.0010, 0.0011)), ("AbsorptionCoefficients", (0.0032, 0.0015, 0.0013) if creek else (0.013, 0.0060, 0.0064))):
        if not link(node(mat, unreal.MaterialExpressionConstant3Vector, -300, 700, constant=unreal.LinearColor(*c, 1)), "", volume, pin):
            out("CHYBA voda", pin)
    # svetelna sit na dne: vlny slunce soustreduji do tenkych pohyblivych car
    net = custom(mat, under + """float2 q = bottom.xy * 0.022 - 250, i = q; float c = 1, t = View.GameTime * 0.55;
[branch] if (deep < 220) { for (int n = 0; n < 4; n++) { float s = t * (1 - 3.5 / (n + 1)); i = q + float2(cos(s - i.x) + sin(s + i.y), sin(s - i.y) + cos(s + i.x)); c += 1 / length(q / (sin(i + s) / 0.005 + 0.0001)); }
c = pow(abs(1.17 - pow(abs(c / 4), 1.4)), 8); return 0.82 + min(c, 2.2) * smoothstep(3, 18, deep) * smoothstep(220, 60, deep); }
return 1;""", F1, pins)
    if not link(net, "", volume, "ColorScaleBehindWater"):
        out("CHYBA voda dno")
    return finish(mat)


def fall_material():
    """Vodopad: prameny padaji tim rychleji, cim jsou niz, mezi nimi je videt skala; proti slunci prosvitaji. Pocatek modelu je na hrane skaly"""
    mat = begin("M_Vodopad")
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("two_sided", True)
    pins = {"LP": (node(mat, unreal.MaterialExpressionLocalPosition, -900, 0), ""), "T": (node(mat, unreal.MaterialExpressionTextureObject, -900, 200, texture=unreal.load_asset(f"{DST}/Textures/T_mraky"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), "")}
    e = custom(mat, """float drop = max(-LP.z, 0) * 0.01, fallen = sqrt(drop * 0.204) - View.GameTime, side = LP.y * 0.01, wide = 2.0 + 0.09 * drop;
side /= 1 + 0.045 * drop;
float a = T.Sample(TSampler, float2(side * 0.85 + LP.x * 0.0009, fallen * 0.62)).r, b = T.Sample(TSampler, float2(side * 1.15, fallen * 1.1 + 0.3)).g, c = T.Sample(TSampler, float2(side * 0.17 + 0.6, fallen * 0.28)).r;
float n = a * 0.42 + b * 0.33 + c * 0.25, edge = smoothstep(1.0, 0.25, abs(LP.y * 0.01) / wide);
Mask = smoothstep(-0.02, 0.05, n - lerp(0.60, 0.40, edge));
float fine = T.Sample(TSampler, float2(side * 2.9, fallen * 0.8 + 0.7)).g;
return lerp(float3(0.05, 0.10, 0.12), float3(0.29, 0.35, 0.375), saturate((n * 0.6 + fine * 0.4 - 0.40) * 5 + 0.010 * drop));""", F3, pins, (("Mask", F1),))
    MEL.connect_material_property(e, "", P.MP_BASE_COLOR)
    through = node(mat, unreal.MaterialExpressionMultiply, -300, 200, const_b=0.32)
    link(e, "", through, "A")
    MEL.connect_material_property(through, "", P.MP_SUBSURFACE_COLOR)
    MEL.connect_material_property(e, "Mask", P.MP_OPACITY_MASK)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 500, r=0.22), "", P.MP_ROUGHNESS)
    finish(mat)
    # triste u paty: mekka ploska, ve ktere stoupa vodni prach
    mat = begin("M_Triste")
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    pins = {"U": (node(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0), ""), "T": (node(mat, unreal.MaterialExpressionTextureObject, -900, 200, texture=unreal.load_asset(f"{DST}/Textures/T_mraky"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), ""),
            "W": (node(mat, unreal.MaterialExpressionWorldPosition, -900, 300), ""), "SD": (node(mat, unreal.MaterialExpressionSceneDepth, -900, 400), ""), "PD": (node(mat, unreal.MaterialExpressionPixelDepth, -900, 500), "")}
    e = custom(mat, """float2 c = U - 0.5; float t = View.GameTime, o = dot(W.xy, 0.0007);
float n = T.Sample(TSampler, U * float2(0.33, 0.28) + float2(o, t * 0.045)).r * 0.6 + T.Sample(TSampler, U * float2(0.75, 0.6) + float2(o - t * 0.012, t * 0.10)).g * 0.4;
return smoothstep(0.5, 0.05, length(c)) * smoothstep(0.25, 0.75, n) * 0.5 * saturate((SD - PD) / 140);""", F1, pins)
    MEL.connect_material_property(e, "", P.MP_OPACITY)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant3Vector, -300, 300, constant=unreal.LinearColor(0.85, 0.88, 0.88, 1)), "", P.MP_EMISSIVE_COLOR)
    return finish(mat)


def mountain_material():
    """Pohori za krajem mapy: barva i s vrzenymi stiny a normala z make_mountains.py, zblizka je doplni skala"""
    mat = begin("M_Hory")
    mat.set_editor_property("tangent_space_normal", False)
    look = lambda name, y, kind: (node(mat, unreal.MaterialExpressionTextureObject, -900, y, texture=unreal.load_asset(f"{DST}/Textures/{name}"), sampler_type=kind), "")
    color, bump = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    pins = {"WP": (node(mat, unreal.MaterialExpressionWorldPosition, -900, -100), ""), "D": look("T_hory_D", 0, color), "N": look("T_hory_N", 100, bump), "C": look("T_cliff_side_D", 200, color), "B": look("T_cliff_side_N", 300, bump)}
    e = custom(mat, """float2 uv = WP.xy / 800000.0 + 0.5, near = float2(WP.x + WP.y * 0.4, WP.z * 1.4) / 9000.0;
float3 n = UnpackNormalMap(N.Sample(NSampler, uv)).xyz, r = UnpackNormalMap(B.Sample(BSampler, near)).xyz;
n.z = max(n.z, 0.12);
float bare = smoothstep(0.86, 0.66, n.z);
Normal = normalize(n + float3(r.xy, 0) * lerp(0.12, 0.55, bare));
return D.Sample(DSampler, uv).rgb * lerp(1, 0.45 + 2.2 * dot(C.Sample(CSampler, near).rgb, float3(0.3, 0.59, 0.11)), 0.25 + 0.6 * bare);""", F3, pins, (("Normal", F3),))
    MEL.connect_material_property(e, "", P.MP_BASE_COLOR)
    MEL.connect_material_property(e, "Normal", P.MP_NORMAL)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 500, r=0.95), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 600, r=0.1), "", P.MP_SPECULAR)
    return finish(mat)


def sky_material():
    """Obloha: barva vzduchu ze SkyAtmosphere a pres ni dve vrstvy mraku z jedne textury, osvetlene od slunce. Stoji zlomek toho co objemove mraky."""
    mat = begin("M_Sky")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("is_sky", True)
    view = node(mat, unreal.MaterialExpressionCameraVectorWS, -900, 0)
    air = node(mat, unreal.MaterialExpressionSkyAtmosphereViewLuminance, -900, 100)
    # pod obzorem je v SkyAtmosphere cerna zeme; z hradu je za horami videt, proto se tam opakuje barva obzoru
    if not link(custom(mat, "float3 d = -normalize(V); d.z = max(d.z, 0.012); return normalize(d);", F3, {"V": (view, "")}), "", air, "WorldDirection"):
        out("CHYBA obloha")
    pins = {"V": (view, ""), "A": (air, ""), "S": (node(mat, unreal.MaterialExpressionSkyAtmosphereLightDirection, -900, 200), ""),
            "D": (node(mat, unreal.MaterialExpressionSkyAtmosphereLightDiskLuminance, -900, 300), ""),
            "T": (node(mat, unreal.MaterialExpressionTextureObject, -900, 400, texture=unreal.load_asset(f"{DST}/Textures/T_mraky"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), "")}
    code = """float3 d = -normalize(V);
float2 uv = d.xy / (max(d.z, 0) + 0.16) * 0.13, wind = View.GameTime * float2(0.0011, 0.0005), sun = normalize(S.xy + 0.0001) * 0.012;
float big = T.Sample(TSampler, uv + wind).r, small = T.Sample(TSampler, uv * 3.1 + wind * 1.7).g;
float toward = T.Sample(TSampler, uv + wind + sun).r;
float body = big * 0.8 + small * 0.2;
float cover = smoothstep(0.50, 0.72, body) * smoothstep(0.015, 0.20, d.z);
float lit = saturate(0.62 + (big - toward) * 7 - 0.55 * smoothstep(0.62, 0.95, body));
float glow = pow(saturate(dot(d, S)), 6);
float3 cloud = lerp(float3(0.55, 0.64, 0.82), float3(2.3, 2.0, 1.65), lit) * (1 + 0.5 * glow * (1 - cover * 0.5));
return lerp(A + D, cloud, cover * 0.92);"""
    MEL.connect_material_property(custom(mat, code, F3, pins), "", P.MP_EMISSIVE_COLOR)
    return finish(mat)


def cloud_shadow_material():
    """Stiny mraku: svetelna funkce slunce, stejna textura jako mraky na obloze v M_Sky; na Nizke kvalite ji vypne r.LightFunctionQuality"""
    mat = begin("M_StinMraku")
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    pins = {"WP": (node(mat, unreal.MaterialExpressionWorldPosition, -900, 0), ""), "T": (node(mat, unreal.MaterialExpressionTextureObject, -900, 200, texture=unreal.load_asset(f"{DST}/Textures/T_mraky"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), "")}
    e = custom(mat, """float2 uv = WP.xy / 62000.0 + View.GameTime * float2(0.0024, 0.0011);
float body = T.SampleLevel(TSampler, uv, 2).r * 0.8 + T.SampleLevel(TSampler, uv * 3.1, 2).g * 0.2;
return lerp(1.0, 0.6, smoothstep(0.57, 0.74, body));""", F1, pins)
    MEL.connect_material_property(e, "", P.MP_EMISSIVE_COLOR)
    return finish(mat)


def air_material():
    """Listky ve vzduchu: vsechny jsou v jednom modelu, seminko maji v barve vrcholu a poletuji v krabici, ktera jde s kamerou. Jeden draw call, nic se nepocita na procesoru."""
    mat = begin("M_Petals")
    mat.set_editor_property("two_sided", True)
    pins = {"C": (node(mat, unreal.MaterialExpressionVertexColor, -900, 0), ""), "LP": (node(mat, unreal.MaterialExpressionLocalPosition, -900, 100), ""), "WP": (node(mat, unreal.MaterialExpressionWorldPosition, -900, 200), ""), "E": (node(mat, unreal.MaterialExpressionCameraPositionWS, -900, 300), "")}
    code = """float t = View.GameTime; float3 box = float3(2400, 2400, 1000);
float3 p = C * box + float3(62 * t + 60 * sin(t * 0.7 + C.x * 20), 24 * t + 60 * cos(t * 0.6 + C.y * 20), -(48 + 34 * C.z) * t);
float3 w = E + (frac((p - E) / box) - 0.5) * box;
float2 a, b;
sincos(t * (1.2 + 2 * C.x) + C.y * 6.28, a.x, a.y);
sincos(t * (0.9 + 1.7 * C.y) + C.z * 6.28, b.x, b.y);
float3 l = float3(LP.x, LP.y * a.y, LP.y * a.x);
l = float3(l.x * b.y - l.y * b.x, l.x * b.x + l.y * b.y, l.z + l.x * 0.5 * b.x);
return w + l * saturate((8500 - min(min(distance(E.xy, float2(0, -20000)), distance(E.xy, float2(8400, -19600))), min(distance(E.xy, float2(-6200, 28500)), distance(E.xy, float2(-28500, 7200))))) / 2500) - WP;"""
    MEL.connect_material_property(custom(mat, code, F3, pins), "", P.MP_WORLD_POSITION_OFFSET)
    # ve vesnici padaji okvetni listky, v bambusovem lese uzke zelene listy, u chramu a v udoli padlych cervene listi javoru
    tone = custom(mat, "return lerp(lerp(float3(0.62, 0.10, 0.03), float3(0.90, 0.50, 0.60), step(E.y, -8000)), float3(0.42, 0.50, 0.12), smoothstep(4800, 6000, E.x) * step(E.y, -8000));", F3, {"E": pins["E"]})
    MEL.connect_material_property(tone, "", P.MP_BASE_COLOR)
    shine = node(mat, unreal.MaterialExpressionMultiply, -300, 400, const_b=0.17)
    link(tone, "", shine, "A")
    MEL.connect_material_property(shine, "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 500, r=0.8), "", P.MP_ROUGHNESS)
    return finish(mat)


def ember_material():
    """Jiskry nad lavou a skretim ohnem: stejny model jako listky, jen stoupaji a sviti"""
    mat = begin("M_Embers")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    pins = {"C": (node(mat, unreal.MaterialExpressionVertexColor, -900, 0), ""), "LP": (node(mat, unreal.MaterialExpressionLocalPosition, -900, 100), ""), "WP": (node(mat, unreal.MaterialExpressionWorldPosition, -900, 200), ""), "E": (node(mat, unreal.MaterialExpressionCameraPositionWS, -900, 300), "")}
    code = """float t = View.GameTime; float3 box = float3(3000, 3000, 900);
float3 p = C * box + float3(34 * t + 70 * sin(t * 0.9 + C.x * 20), 70 * cos(t * 0.8 + C.y * 20), (70 + 90 * C.z) * t);
float3 w = E + (frac((p - E) / box) - 0.5) * box;
float zone = max(saturate((5600 - distance(w.xy, float2(25500, 29000))) / 1500), saturate((1300 - distance(w.xy, float2(1000, 18500))) / 700));
float2 r; sincos(t * (2 + 3 * C.x) + C.y * 6.28, r.x, r.y);
float s = zone * (0.30 + 0.45 * C.z) * (0.6 + 0.4 * sin(t * 9 + C.x * 50));
return w + float3(LP.x * r.y, LP.x * r.x, LP.y) * s - WP;"""
    MEL.connect_material_property(custom(mat, code, F3, pins), "", P.MP_WORLD_POSITION_OFFSET)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant3Vector, -300, 300, constant=unreal.LinearColor(14.0, 3.6, 0.5, 1)), "", P.MP_EMISSIVE_COLOR)
    return finish(mat)


def stalk_material():
    """Bambus a rakosi: listy jsou skutecne trojuhelniky, zadna pruhledna textura; prosvitaji proti slunci a kyvou se, cim vys, tim vic (High = vyska v cm)"""
    mat = begin("M_Stalk")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("two_sided", True)
    d = node(mat, unreal.MaterialExpressionTextureSampleParameter2D, -900, 0, parameter_name="Color", texture=unreal.load_asset(f"{DST}/Textures/T_boulder_01_D"))
    tint = custom(mat, "return C * lerp(0.6, 1.0, R) * lerp(float3(1.0, 0.88, 1.0), float3(1.25, 0.92, 0.7), frac(R * 7.3) * 0.6);", F3, {"C": (d, "RGB"), "R": (node(mat, unreal.MaterialExpressionPerInstanceRandom, -900, 300), "")})
    MEL.connect_material_property(tint, "", P.MP_BASE_COLOR)
    through = node(mat, unreal.MaterialExpressionMultiply, -100, 200, const_b=0.7)
    link(tint, "", through, "A")
    MEL.connect_material_property(through, "", P.MP_SUBSURFACE_COLOR)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 500, r=0.55), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 600, r=0.25), "", P.MP_SPECULAR)
    code = """float k = saturate(LP.z / H), t = View.GameTime + dot(WP.xy, float2(0.0021, 0.0013)), gust = 0.65 + 0.35 * sin(t * 0.37);
float2 sway = float2(sin(t * 0.9) + 0.45 * sin(t * 2.3 + 1), 0.6 * cos(t * 0.75) + 0.3 * sin(t * 1.9)) * H * 0.028 * k * k * gust;
float flutter = sin(t * 5.1 + dot(WP, float3(0.05, 0.043, 0.037))) * H * 0.0016 * k * saturate(length(LP.xy) / (H * 0.07) - 0.3);
// listy bambusu kolem kamery a mezi ni a hrdinou se kazdy zvlast stahnou do sve stopky, jinak by zakryly hrdinu i postavu, se kterou mluvi
float3 root = WP + STEM, line3 = HERO.xyz - CAM; float at = saturate(dot(root - CAM, line3) / max(1, dot(line3, line3)));
float near = H > 500 ? max(smoothstep(430, 260, length(root.xy - CAM.xy)), smoothstep(210, 120, length(root - CAM - at * line3))) : 0;
return float3(sway, flutter) + STEM * near;"""
    stem = node(mat, unreal.MaterialExpressionTransform, -700, 1400, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    # cestu ke stopce v metrech uklada leaf_roots() v prepare_japan.py, import ma obracenou osu Y i V
    link(custom(mat, "return float3(A.x, A.y - 1, B.x) * 100;", F3, {"A": (node(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 1400, coordinate_index=1), ""), "B": (node(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 1500, coordinate_index=2), "")}), "", stem, "")
    pins = {"STEM": (stem, ""), "HERO": hero_pin(mat, -900, 1600), "CAM": (node(mat, unreal.MaterialExpressionCameraPositionWS, -900, 1500), ""), "LP": (node(mat, unreal.MaterialExpressionLocalPosition, -900, 900, local_origin=unreal.LocalPositionOrigin.INSTANCE), ""), "WP": (node(mat, unreal.MaterialExpressionWorldPosition, -900, 1000), ""),
            "H": (node(mat, unreal.MaterialExpressionScalarParameter, -900, 1200, parameter_name="High", default_value=1080.0), "")}
    MEL.connect_material_property(custom(mat, code, F3, pins), "", P.MP_WORLD_POSITION_OFFSET)
    return finish(mat)


def flame_material():
    """Plamen na dvou zkrizenych ploskach, jen pricita svetlo"""
    mat = begin("M_Flame")
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    uv = node(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    code = """struct N { float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5); }
 float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); } } q;
float t = View.GameTime, y = 1 - U.y; float2 p = float2(U.x * 5, U.y * 4 + t * 2.6);
float n = q.n(p) * 0.6 + q.n(p * 2.3 + float2(3, t)) * 0.4;
float x = (U.x - 0.5 + (n - 0.5) * 0.35 * y) * 2, w = 0.75 * sqrt(saturate(y * 6)) * pow(saturate(1 - y), 0.75);
float f = saturate((w - abs(x)) * 3) * saturate(n * 1.9 - y * 0.7);
return (float3(1.0, 0.22, 0.03) * f + float3(1.0, 0.6, 0.15) * f * f * f) * 9;"""
    MEL.connect_material_property(custom(mat, code, F3, {"U": (uv, "")}), "", P.MP_EMISSIVE_COLOR)
    return finish(mat)


SWAY = """float k = saturate(LP.z / High), t = View.GameTime * 1.7 + (WP.x + WP.y) * 0.004;
// poryvy bezi po louce ve vlnach a pred hrdinou se trava rozestoupi
float gust = pow(0.5 + 0.5 * sin(View.GameTime * 0.9 - (WP.x * 0.8 + WP.y * 0.6) * 0.0016 + sin(WP.y * 0.0011)), 3);
float2 away = WP.xy - Hero.xy; float near = smoothstep(95, 25, length(away)) * step(abs(WP.z - Hero.z), 130);
float3 move = float3(sin(t) + 2.2 * gust, cos(t * 0.8) + 1.6 * gust, 0) * k * k * Bend * (0.5 + 0.5 * sin(t * 0.31) + 0.6 * gust) + float3(away / (length(away) + 1) * 30, -High * 0.5) * near * k;
// na konci dohledu se trava zasune do zeme, aby nemizela skokem
return move - float3(0, 0, 2.2 * LP.z) * (1 - Fade);"""


def plant_material():
    """Trava, kapradi, kere: vyrezane listy, prosvitaji proti slunci a hybe s nimi vitr"""
    mat = begin("M_Plant")
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("opacity_mask_clip_value", 0.4)
    tex = {}
    for i, (name, short, sampler) in enumerate((("Color", "D", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), ("Normal", "N", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL), ("Alpha", "A", unreal.MaterialSamplerType.SAMPLERTYPE_ALPHA))):
        tex[name] = node(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1100, 300 * i, parameter_name=name, texture=unreal.load_asset(f"{DST}/Textures/T_grass_medium_01_{short}"), sampler_type=sampler)
    tint = node(mat, unreal.MaterialExpressionVectorParameter, -1100, -300, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1))
    rnd_node = node(mat, unreal.MaterialExpressionPerInstanceRandom, -1100, -400)
    vary = node(mat, unreal.MaterialExpressionLinearInterpolate, -900, -400, const_a=0.7, const_b=1.25)
    link(rnd_node, "", vary, "Alpha")
    a = node(mat, unreal.MaterialExpressionMultiply, -800, -100)
    link(tex["Color"], "RGB", a, "A")
    link(tint, "", a, "B")
    b = node(mat, unreal.MaterialExpressionMultiply, -650, -100)
    link(a, "", b, "A")
    link(vary, "", b, "B")
    MEL.connect_material_property(b, "", P.MP_BASE_COLOR)
    through = node(mat, unreal.MaterialExpressionMultiply, -500, 100, const_b=0.8)
    link(b, "", through, "A")
    MEL.connect_material_property(through, "", P.MP_SUBSURFACE_COLOR)
    MEL.connect_material_property(tex["Alpha"], "", P.MP_OPACITY_MASK)
    MEL.connect_material_property(tex["Normal"], "RGB", P.MP_NORMAL)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 500, r=0.75), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 600, r=0.2), "", P.MP_SPECULAR)
    # vitr: spicka se kyve podle vysky nad korenem, koren stoji
    code = f"float High = 60, Bend = 6; {SWAY}"
    pins = {"LP": (node(mat, unreal.MaterialExpressionLocalPosition, -900, 900, local_origin=unreal.LocalPositionOrigin.INSTANCE), ""), "WP": (node(mat, unreal.MaterialExpressionWorldPosition, -900, 1000), ""), "Hero": hero_pin(mat, -900, 1100), "Fade": (node(mat, unreal.MaterialExpressionPerInstanceFadeAmount, -900, 1200), "")}
    MEL.connect_material_property(custom(mat, code, F3, pins), "", P.MP_WORLD_POSITION_OFFSET)
    return finish(mat)


def grass_material(source):
    """Stebla z balicku s vlastni barvou: u korene tmava, spicka svetla, ve stejnych skvrnach jako zem v M_Ground; vlni se v poryvech, uhyba hrdinovi a v dalce se zasune do zeme"""
    mat = begin("M_Trava")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("tangent_space_normal", False)
    masked = unreal.load_asset(f"{source}/M_FieldGrass_01").get_editor_property("blend_mode") == unreal.BlendMode.BLEND_MASKED
    d = node(mat, unreal.MaterialExpressionTextureSample, -1100, 0, texture=unreal.load_asset(f"{source}/T_FieldGrass_01_D"))
    local = (node(mat, unreal.MaterialExpressionLocalPosition, -900, 900, local_origin=unreal.LocalPositionOrigin.INSTANCE), "")
    world = (node(mat, unreal.MaterialExpressionWorldPosition, -900, 1000), "")
    pins = {"C": (d, "RGB"), "LP": local, "WP": world, "R": (node(mat, unreal.MaterialExpressionPerInstanceRandom, -900, 700), ""),
            "MT": (node(mat, unreal.MaterialExpressionTextureObject, -900, 500, texture=unreal.load_asset("/Engine/EngineMaterials/T_Default_MacroVariation")), "")}
    e = custom(mat, """float k = saturate(LP.z / 21), m = MT.SampleLevel(MTSampler, WP.xy / 5200.0, 0).r * MT.SampleLevel(MTSampler, WP.xy / 23000.0, 0).r;
float3 tip = lerp(float3(0.086, 0.155, 0.032), float3(0.112, 0.165, 0.042), saturate(R * 0.75 + m * 0.5 - 0.25));
return lerp(float3(0.014, 0.028, 0.008), tip, k) * lerp(0.7, 1.35, saturate(m * 1.6)) * lerp(0.45, 1.55, saturate(dot(C, float3(0.3, 0.59, 0.11)) * 11));""", F3, pins)
    MEL.connect_material_property(e, "", P.MP_BASE_COLOR)
    through = node(mat, unreal.MaterialExpressionMultiply, -100, 200, const_b=0.6)
    link(e, "", through, "A")
    MEL.connect_material_property(through, "", P.MP_SUBSURFACE_COLOR)
    if masked:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        MEL.connect_material_property(d, "A", P.MP_OPACITY_MASK)
    # normala skoro vzhuru: louka chyta svetlo stejne jako zem pod ni a neblika
    MEL.connect_material_property(custom(mat, "return normalize(N * 0.9 + float3(0, 0, 1));", F3, {"N": (node(mat, unreal.MaterialExpressionVertexNormalWS, -900, 300), "")}), "", P.MP_NORMAL)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 500, r=0.6), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 600, r=0.12), "", P.MP_SPECULAR)
    code = f"float High = 21, Bend = 11; {SWAY}"
    MEL.connect_material_property(custom(mat, code, F3, {"LP": local, "WP": world, "Hero": hero_pin(mat, -900, 1100), "Fade": (node(mat, unreal.MaterialExpressionPerInstanceFadeAmount, -900, 1200), "")}), "", P.MP_WORLD_POSITION_OFFSET)
    out("M_Trava", "vyrez" if masked else "plna stebla")
    return finish(mat)


def sakura_material(name, color, normal, trunk, leaves, tones):
    """Kvet sakury, cerveny javor nebo zelene listi: tvar listu z balicku, barvy z tones. Pod vyskou trunk (cm) zustava puvodni barva kmene, to potrebuje placaty strom do dalky"""
    mat = begin(name)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("two_sided", True)
    d = node(mat, unreal.MaterialExpressionTextureSample, -1100, 0, texture=unreal.load_asset(color))
    n = node(mat, unreal.MaterialExpressionTextureSample, -1100, 300, texture=unreal.load_asset(normal), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    code = f"""float lum = dot(C, float3(0.3, 0.59, 0.11));
float k = saturate((LP.z - {trunk}) / 250.0);
float spot = 0.5 + 0.5 * sin(WP.x * 0.021 + R * 40) * sin(WP.y * 0.017) * sin(WP.z * 0.024);
float3 pink = lerp(float3{tones[0]}, float3{tones[1]}, saturate(spot * 0.8 + R * 0.35));
return lerp(C, pink * lerp(0.6, 1.1, saturate(lum * 5)), k);"""
    pins = {"C": (d, "RGB"), "R": (node(mat, unreal.MaterialExpressionPerInstanceRandom, -900, 700), ""), "WP": (node(mat, unreal.MaterialExpressionWorldPosition, -900, 800), ""),
            "LP": (node(mat, unreal.MaterialExpressionLocalPosition, -900, 900, local_origin=unreal.LocalPositionOrigin.INSTANCE), "")}
    e = custom(mat, code, F3, pins)
    MEL.connect_material_property(e, "", P.MP_BASE_COLOR)
    through = node(mat, unreal.MaterialExpressionMultiply, -100, 200, const_b=0.7)
    link(e, "", through, "A")
    MEL.connect_material_property(through, "", P.MP_SUBSURFACE_COLOR)
    MEL.connect_material_property(d, "A", P.MP_OPACITY_MASK)
    MEL.connect_material_property(n, "RGB", P.MP_NORMAL)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 500, r=0.6), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionConstant, -300, 600, r=0.3), "", P.MP_SPECULAR)
    # vitr ze SpeedTree se stejnym nastavenim, jake ma puvodni listi; hybe jim WindDirectionalSource v mape
    old = MEL.get_material_property_input_node(unreal.load_asset(leaves), P.MP_WORLD_POSITION_OFFSET)
    keep = {k: old.get_editor_property(k) for k in ("geometry_type", "wind_type", "lod_type", "billboard_threshold", "accurate_wind_velocities")}
    MEL.connect_material_property(node(mat, unreal.MaterialExpressionSpeedTree, -300, 800, **keep), "", P.MP_WORLD_POSITION_OFFSET)
    return finish(mat)


def tree(name, source, swap=None):
    """Kopie stromu z balicku, ktera muze mit jine listi"""
    full = f"{DST}/{name}"
    mesh = unreal.load_asset(full) if EAL.does_asset_exist(full) else EAL.duplicate_asset(source, full)
    if swap:
        mesh.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=next((m for key, m in swap.items() if key in str(s.get_editor_property("material_interface").get_name())), s.get_editor_property("material_interface")), material_slot_name=s.get_editor_property("material_slot_name")) for s in mesh.get_editor_property("static_materials")])
        # placata ruzova sakura do dalky vypadala jako strepy, posledni stupen se proto skoro nepouzije
        if name in ("SM_Sakura", "SM_Javor"):
            SMES.set_lod_screen_sizes(mesh, [1.0, 0.5, 0.2, 0.001])
    EAL.save_loaded_asset(mesh, False)
    out(name, *(mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())), *(s.get_editor_property("material_interface").get_name() for s in mesh.get_editor_property("static_materials")))


def textured(name, parent, asset, tint=(1, 1, 1)):
    inst = instance(name, DST, parent, tint)
    for param, short in (("Color", "D"), ("Normal", "N"), ("Alpha", "A")):
        path = f"{DST}/Textures/T_{asset}_{short}"
        if EAL.does_asset_exist(path):
            MEL.set_material_instance_texture_parameter_value(inst, param, unreal.load_asset(path))
        elif param == "Normal" and parent.get_name() == "M_Object":
            MEL.set_material_instance_texture_parameter_value(inst, param, unreal.load_asset("/Engine/EngineMaterials/DefaultNormal"))
    MEL.update_material_instance(inst)
    EAL.save_loaded_asset(inst, False)
    return inst


# brany do rumelkove cervene jako ve Fushimi Inari, oranzove skeny kamenu do seda
TINTS = dict(torii=(2.1, 1.05, 0.85), boulder_01=(0.72, 0.95, 1.25), namaqualand_cliff_01=(0.85, 1.0, 1.25), rock_moss_set_01=(0.95, 1.2, 1.6), rock_moss_set_02=(0.9, 1.0, 1.2))
if not JEN:
    hero_collection()
    ground_material()
    water_material()
    water_material("M_Potok", True)
    fall_material()
    mountain_material()
    sky_material()
    cloud_shadow_material()
    air_material()
    ember_material()
    flame_material()
if JEN:
    solid, plant, cloth, fine, stalk = (unreal.load_asset(f"{DST}/{n}") for n in ("M_Object", "M_Plant", "M_Cloth", "M_Detail", "M_Stalk"))
else:
    solid, plant, cloth, fine, stalk = object_material(), plant_material(), object_material("M_Cloth", True), object_material("M_Detail", detail=True), stalk_material()
surfaces = {}
for name, (tex, tint, values) in LOOKS.items():
    surfaces[name] = textured(f"MI_{name}", solid, tex, tint)
    for k, v in values.items():
        MEL.set_material_instance_scalar_parameter_value(surfaces[name], k, v)
    EAL.save_loaded_asset(surfaces[name], False)
for asset in ASSETS + HOUSES:
    leafy = EAL.does_asset_exist(f"{DST}/Textures/T_{asset}_A")
    own = EAL.does_asset_exist(f"{DST}/Textures/T_{asset}_D") and textured(f"MI_{asset}", plant if leafy else fine if asset in ("torii", "lucerna") else cloth if asset == "girlanda" else stalk if asset in ("bambus", "rakosi", "lekniny") else solid, asset, TINTS.get(asset, (1, 1, 1)))
    for mesh in meshes(asset, not leafy, asset in HOUSES):
        slots = mesh.get_editor_property("static_materials")
        names = [str(s.get_editor_property("material_slot_name")) for s in slots]
        mesh.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=surfaces.get(n) or own, material_slot_name=n) for n in names])
        assert own or all(n in surfaces for n in names), (asset, names)
        if any(n in surfaces for n in names):
            out(asset, "povrchy", names)
        EAL.save_loaded_asset(mesh, False)
if JEN:
    out("hotovo jen", *JEN)
    raise SystemExit
for name, pack in (("praporek", "doplnky"), ("zastava", "vybava")):
    flag = unreal.load_asset(f"{DST}/{pack}/{pack}_{name}")
    flag.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=textured(f"MI_{name}", cloth, pack), material_slot_name="Main")])
    EAL.save_loaded_asset(flag, False)
# do bambusu se narazi jen u stebel dole, listi nevadi
for path in EAL.list_assets(f"{DST}/bambus", False):
    stem = unreal.load_asset(path)
    if isinstance(stem, unreal.StaticMesh):
        body = stem.get_editor_property("body_setup")
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        shape = body.get_editor_property("agg_geom")
        stems = unreal.KSphylElem()
        for k, v in dict(center=unreal.Vector(23, -16, 170), radius=55.0, length=260.0).items():
            stems.set_editor_property(k, v)
        shape.set_editor_property("sphyl_elems", [stems])
        body.set_editor_property("agg_geom", shape)
        EAL.save_loaded_asset(stem, False)
        out("bambus narazi", len(body.get_editor_property("agg_geom").get_editor_property("sphyl_elems")))
# zare a lesk: lak na branach, glazovane tasky, krystal kamene Metin, papirove lampiony
for name, values in dict(metin=dict(Glow=9.0, Rough=0.35), torii=dict(Rough=0.45), hostinec=dict(Rough=0.5, Glow=5.0), lampion=dict(Lamp=2.6), girlanda=dict(Lamp=2.2, Rope=1.0), praporek=dict(Rough=0.8), zastava=dict(Rough=0.85), doplnky=dict(Rough=0.7), vybava=dict(Rough=0.68), rakosi=dict(High=190.0), lekniny=dict(High=90000.0), kovarna=dict(Rough=0.6, Glow=5.0)).items():
    for k, v in values.items():
        MEL.set_material_instance_scalar_parameter_value(unreal.load_asset(f"{DST}/MI_{name}"), k, v)
    EAL.save_asset(f"{DST}/MI_{name}", False)

# po desti: strechy, dlazba a kameny jsou navrchu mokre, omitka skoro ne
for name, wet in dict(boulder_01=0.8, rock_moss_set_01=0.5, rock_moss_set_02=0.5, namaqualand_cliff_01=0.4, metin=0.3, torii=0.7, lucerna=0.7, doplnky=0.5, vybava=0.5).items():
    MEL.set_material_instance_scalar_parameter_value(unreal.load_asset(f"{DST}/MI_{name}"), "Wet", wet)
    MEL.set_material_instance_scalar_parameter_value(unreal.load_asset(f"{DST}/MI_{name}"), "Posts", float(name == "torii"))
    if name == "lucerna":
        for short in "DN":
            MEL.set_material_instance_texture_parameter_value(unreal.load_asset(f"{DST}/MI_{name}"), f"Detail{short}", unreal.load_asset(f"{DST}/Textures/T_boulder_01_{short}"))
        MEL.set_material_instance_scalar_parameter_value(unreal.load_asset(f"{DST}/MI_{name}"), "DetailGain", 7.8)
    EAL.save_asset(f"{DST}/MI_{name}", False)

# kvadr na schody k pagode
if not EAL.does_asset_exist(f"{DST}/SM_Stupen"):
    EAL.duplicate_asset("/Engine/BasicShapes/Cube", f"{DST}/SM_Stupen")
block = unreal.load_asset(f"{DST}/SM_Stupen")
block.set_material(0, step_material())
EAL.save_loaded_asset(block, False)

TREES = "/Game/KiteDemo/Environments/Trees"

def crown(name, tones):
    atlas, far = f"{TREES}/HillTree_02/T_HillTree_01_Atlas", f"{TREES}/HillTree_Tall_02/T_HillTree_Tall_01_Atlas_Billboards"
    return {"Leaves": sakura_material(name, f"{atlas}_Tex", f"{atlas}_Normal_Tex", -9999, f"{TREES}/HillTree_02/HillTree_01_Leaves_Mat2", tones),
            "Billboard": sakura_material(f"{name}_Far", f"{far}_Tex", f"{far}_Normal_Tex", 500, f"{TREES}/HillTree_Tall_02/HillTree_Tall_01_Billboard_Mat", tones)}


# barvy listi: tmava uvnitr koruny, svetla na slunci
for name, leaves, tones in (("SM_Tree", "M_Listi", ((0.020, 0.050, 0.013), (0.076, 0.122, 0.027))), ("SM_Sakura", "M_Sakura", ((0.74, 0.20, 0.33), (0.92, 0.52, 0.62))), ("SM_Javor", "M_Javor", ((0.40, 0.026, 0.016), (0.74, 0.135, 0.030)))):
    tree(name, f"{TREES}/HillTree_Tall_02/HillTree_Tall_02", crown(leaves, tones))
GRASS = "/Game/KiteDemo/Environments/Foliage/Grass/FieldGrass"
tree("SM_Trava", f"{GRASS}/SM_FieldGrass_01", {"FieldGrass": grass_material(GRASS)})


def calm_needles(name, source):
    """Jehlici borovice z balicku: vetve stoji a jehlici se na nich houpalo naplno, tady ma jen zlomek pohybu"""
    full = f"{DST}/{name}"
    mat = unreal.load_asset(full) if EAL.does_asset_exist(full) else EAL.duplicate_asset(source, full)
    windy = MEL.get_material_property_input_node(mat, P.MP_WORLD_POSITION_OFFSET)
    if isinstance(windy, unreal.MaterialExpressionSpeedTree):
        keep = {k: windy.get_editor_property(k) for k in ("geometry_type", "lod_type", "billboard_threshold", "accurate_wind_velocities")}
        still = node(mat, unreal.MaterialExpressionSpeedTree, -600, 1500, wind_type=unreal.SpeedTreeWindType.STW_NONE, **keep)
        mix = node(mat, unreal.MaterialExpressionLinearInterpolate, -300, 1500, const_alpha=0.15)
        link(still, "", mix, "A")
        link(windy, "", mix, "B")
        MEL.connect_material_property(mix, "", P.MP_WORLD_POSITION_OFFSET)
    return finish(mat)


tree("SM_Pine", f"{TREES}/ScotsPineTall_01/ScotsPineTall_01", {"Leaves": calm_needles("M_BoroviceListi", f"{TREES}/ScotsPine_01/ScotsPine_01_Leaves_Mat"), "Fronds": calm_needles("M_BoroviceJehlici", f"{TREES}/ScotsPine_01/ScotsPine_01_Fronds_Mat"),
                                                                    "Billboard": calm_needles("M_BoroviceDal", f"{TREES}/ScotsPineTall_01/ScotsPineTall_01_Billboard_Mat")})
out("hotovo")
