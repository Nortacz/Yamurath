"""Nahraje panel, mapu a obrazky kouzel z make_ui.py a make_map.py, vyrobi zive casti panelu (nadoby, odpocet, kulata mapa) a priradi castice ke kouzlum.
Nadoba: Fill = hladina, Boil = jak moc se vari. Kouzlo: Cool = zbyvajici dil odpoctu, Flash = zablesk po dobiti, Missing = chybi mana nebo lektvar."""
import glob
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lowpoly import *  # noqa: E402,F403

DST = "/Game/Metin/Icons"
P = unreal.MaterialProperty
F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT4

VESSEL = """
struct N { float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5); }
 float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); } } q;
float t = View.RealTime;
float2 p = float2(U.x - 0.5, 0.5 - U.y) * 2;      // -1 az 1, nahoru kladne
float r = length(p), z = sqrt(saturate(1 - r * r));
// hladina: male vlnky v klidu, velke pri varu; trochu mista nahore i dole, aby byla vzdy videt
float level = lerp(-0.86, 0.9, Fill);
float wave = (0.018 + 0.045 * Boil) * (sin(p.x * 7 + t * (1.6 + 5 * Boil)) + 0.6 * sin(p.x * 13 - t * (2.3 + 6 * Boil))) + Boil * 0.05 * (q.n(float2(p.x * 9, t * 7)) - 0.5);
float d = level + wave - p.y;                     // hloubka pod hladinou
float wet = smoothstep(0, 0.02, d);
// proudeni: dve vrstvy vzduseneho sumu se roztaceji proti sobe
float2 s = p / (0.55 + 0.45 * z);
float swirl = q.n(s * 2.6 + float2(t * 0.16, -t * 0.22)) * 0.6 + q.n(s * 5.5 + float2(-t * 0.3, -t * 0.4)) * 0.4;
float lit = 0.20 + 0.65 * z * swirl + 0.55 * exp(-abs(d) * 6) + 0.18 * saturate(p.y + 0.4);
float3 deep = Color * Color * 0.18, col = lerp(deep, Color, saturate(lit)) + float3(1, 1, 1) * 0.10 * pow(saturate(swirl * z), 4);
// bubliny: mrizka sloupcu stoupa vzhuru, pri varu je jich vic, jsou vetsi a rychlejsi
float foam = 0;
for (int i = 0; i < 3; i++)
{
 float size = 5.0 + i * 3.5, speed = (0.35 + 0.22 * i) * (1 + 2.6 * Boil);
 float2 g = float2(p.x * size, p.y * size - t * speed * size * 0.5 + i * 17.3), c = floor(g), f = frac(g) - 0.5;
 float k = q.h(c + i * 7.7), on = step(1 - (0.14 + 0.62 * Boil), k);
 f -= (float2(q.h(c + 3.1), q.h(c + 9.2)) - 0.5) * 0.5 + float2(0.10 * sin(t * 5 + k * 40), 0);
 float R = 0.13 + 0.17 * q.h(c + 5.5), e = length(f) / R;
 foam += on * (smoothstep(0.55, 0.95, e) * smoothstep(1.15, 0.95, e) * 0.8 + exp(-dot(f - R * float2(-0.35, 0.4), f - R * float2(-0.35, 0.4)) * 220) * 0.9);
}
col += lerp(Color, 1, 0.55) * foam * smoothstep(0.02, 0.10, d) * (0.45 + 0.55 * Boil);
// pena na hladine
col = lerp(col, lerp(Color, 1, 0.65), smoothstep(0.06, 0.0, abs(d - 0.02)) * (0.45 + 0.5 * Boil));
// pri nedostatku nadoba tepe
col *= 1 + Boil * 0.45 * (0.5 + 0.5 * sin(t * 6.5));
float3 empty = lerp(float3(0.004, 0.004, 0.007), Color * 0.05 * (1 + Boil * (1 + sin(t * 6.5))), z);
col = lerp(empty, col, wet);
// sklo: tmavy okraj, svetla hrana dole, dva odlesky
col *= lerp(0.35, 1, smoothstep(1.0, 0.72, r));
col += lerp(Color, 1, 0.3) * 0.22 * smoothstep(0.80, 0.97, r) * saturate(-p.y - 0.15);
float2 a = (p - float2(-0.30, 0.56)) * float2(1.5, 3.1);
col += 0.42 * exp(-dot(a, a) * 2.6) + 0.7 * exp(-dot(p - float2(-0.5, 0.42), p - float2(-0.5, 0.42)) * 220);
return float4(col, smoothstep(1.0, 0.975, r));
"""

SKILL = """
float2 p = float2(U.x - 0.5, 0.5 - U.y);
float t = View.RealTime;
float3 grey = dot(C, float3(0.3, 0.59, 0.11));
float3 col = lerp(C, grey * float3(0.22, 0.30, 0.55), Missing * 0.85);
// odpocet: tma ubyva dokola po smeru hodin od dvanacti
float a = frac(atan2(p.x, p.y) / 6.2831853 + 1);
float dark = step(a, Cool) * step(0.0005, Cool);
col = lerp(col, grey * float3(0.10, 0.09, 0.13), dark * 0.88);
// zlata rucicka na hrane odpoctu
float c = Cool * 6.2831853;
float2 dir = float2(sin(c), cos(c));
float along = dot(p, dir), side = abs(dot(p, float2(dir.y, -dir.x)));
float hand = step(0.0005, Cool) * step(0, along);
col += float3(1.0, 0.62, 0.18) * hand * (exp(-side * side * 9000) * 1.6 + exp(-side * 26) * 0.45 * (1 - dark * 0.6));
// zablesk, kdyz je kouzlo zase pripravene, a tichy pobihajici lesk
float e = max(abs(p.x), abs(p.y));
col += float3(1.0, 0.82, 0.45) * Flash * (0.55 + 1.6 * smoothstep(0.34, 0.5, e));
col += float3(1.0, 0.95, 0.8) * 0.16 * (1 - dark) * (1 - Missing) * step(Cool, 0.0005) * exp(-pow((p.x + p.y * 0.6 + 1.2 - frac(t * 0.16) * 6) * 9, 2));
col *= lerp(1, 0.55, smoothstep(0.42, 0.5, e));
return float4(col, A);
"""

MAP = """
float2 p = U - 0.5;
float2 m = Center.xy + p * Zoom;
float4 c = PaperTex.SampleLevel(PaperTexSampler, saturate(m), 0);
float inside = c.a * step(0, m.x) * step(0, m.y) * step(m.x, 1) * step(m.y, 1);
float3 col = lerp(float3(0.10, 0.065, 0.04), c.rgb, inside);
float r = length(p) * 2;
return float4(col * lerp(1, 0.55, smoothstep(0.72, 1.0, r)), smoothstep(1.0, 0.985, r));
"""

# znak: R vnejsi prstenec se zverokruhem, G hvezda, B znak uprostred; prvni dva se otaci proti sobe
SEAL = """
float t = View.GameTime;
float2 p = U - 0.5;
float r = length(p) * 2;
float2 a = float2(cos(t * 0.45), sin(t * 0.45)), b = float2(cos(t * 0.8), -sin(t * 0.8));
float2 u = float2(dot(p, a), dot(p, float2(-a.y, a.x))) + 0.5, v = float2(dot(p, b), dot(p, float2(-b.y, b.x))) + 0.5;
float m = SealTex.SampleLevel(SealTexSampler, u, 0).r + SealTex.SampleLevel(SealTexSampler, v, 0).g * 0.9 + SealTex.SampleLevel(SealTexSampler, U, 0).b * (1.1 + 0.3 * sin(t * 7));
m += 0.10 * exp(-pow((r - 0.8) * 5, 2)) + 0.06 * saturate(1 - r);
return m * step(r, 1);
"""


def seal_material():
    """Promitne se na zem jako obtisk, jen sviti"""
    mat, _ = fresh("M_Seal", DST, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    e = custom(mat, SEAL.replace("SealTex", "Seal"), F1, {"U": (node(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0), ""), "Seal": (node(mat, unreal.MaterialExpressionTextureObjectParameter, -900, 200, parameter_name="Seal", texture=art["Znak1"]), "")})
    glow = node(mat, unreal.MaterialExpressionMultiply, -200, 0, const_b=2.0)
    MEL.connect_material_expressions(node(mat, unreal.MaterialExpressionVectorParameter, -500, 200, parameter_name="Color", default_value=unreal.LinearColor(1, 0.6, 0.1, 1)), "", glow, "A")
    MEL.connect_material_property(glow, "", P.MP_EMISSIVE_COLOR)
    fade = node(mat, unreal.MaterialExpressionMultiply, -200, 300)
    MEL.connect_material_expressions(e, "", fade, "A")
    MEL.connect_material_expressions(node(mat, unreal.MaterialExpressionScalarParameter, -500, 400, parameter_name="Opacity", default_value=1.0), "", fade, "B")
    MEL.connect_material_property(fade, "", P.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    return mat


def ui_material(name, code, pins):
    mat, _ = fresh(f"M_UI_{name}", DST, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_UI)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    inputs = {"U": (node(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0), "")}
    for i, (pin, value) in enumerate(pins.items()):
        y = 150 * (i + 1)
        if isinstance(value, tuple):
            inputs[pin] = (node(mat, unreal.MaterialExpressionVectorParameter, -900, y, parameter_name=pin, default_value=unreal.LinearColor(*value)), "")
        elif isinstance(value, unreal.Texture2D):
            inputs[pin] = (node(mat, unreal.MaterialExpressionTextureObjectParameter, -900, y, parameter_name=pin, texture=value), "")
        elif value == "icon":
            icon_node = node(mat, unreal.MaterialExpressionTextureSampleParameter2D, -900, y, parameter_name="Icon", texture=art["Kouzlo1"])
            inputs["C"], inputs["A"] = (icon_node, "RGB"), (icon_node, "A")
        else:
            inputs[pin] = (node(mat, unreal.MaterialExpressionScalarParameter, -900, y, parameter_name=pin, default_value=value), "")
    e = custom(mat, code, F4, inputs)
    for i, (mask, prop) in enumerate(((dict(r=True, g=True, b=True, a=False), P.MP_EMISSIVE_COLOR), (dict(r=False, g=False, b=False, a=True), P.MP_OPACITY))):
        m = node(mat, unreal.MaterialExpressionComponentMask, -100, 200 * i, **mask)
        MEL.connect_material_expressions(e, "", m, "")
        if not MEL.connect_material_property(m, "", prop):
            out("CHYBA vystup", name)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    out("material", name, MEL.get_statistics(mat).num_pixel_shader_instructions)
    return mat


folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Panel")
art = {n: icon(n, "Panel") for n in sorted(os.path.basename(f)[:-4] for f in glob.glob(folder + "/*.png")) if not n.startswith("nahled")}
# mapa je velka a pro kazdy jazyk zvlast; stlacena zabere ctvrtinu pameti grafiky a rozdil neni videt
for n in ("Mapa", "MapaEn"):
    art[n].set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
    EAL.save_loaded_asset(art[n], False)
for n in ("HealthPotion", "ManaPotion"):
    art[n] = unreal.load_asset(f"{DST}/T_{n}")
materials = {
    "Nadoba": ui_material("Vessel", VESSEL, dict(Fill=1.0, Boil=0.0, Color=(1.0, 0.03, 0.02, 1.0))),
    "Kouzlo": ui_material("Skill", SKILL, dict(Icon="icon", Cool=0.0, Flash=0.0, Missing=0.0)),
    "Mapa": ui_material("Map", MAP, dict(PaperTex=art["Mapa"], Center=(0.5, 0.5, 0.0, 0.0), Zoom=0.25)),
    "Znak": seal_material(),
}

FX = "/Game/ParagonGreystone/FX/Particles/Greystone"
particles = {}
for name, path in dict(
    Aura="Skins/Novaborn/P_Greystone_Novaborn_Spawn_Light",
    Toceni="Skins/Novaborn/P_Greystone_Novaborn_HToKill_Impact",
    Vypad="Abilities/ClearAPath/FX/P_Greystone_ClearAPath_Impact",
    Dopad="Abilities/LeapAOE/FX/P_Greystone_LeapAOE_GroundSmash",
    Level="Skins/Novaborn/P_Greystone_Novaborn_HToKill_Resurrect",
    Kamen="Abilities/Ultimate/FX/P_Greystone_HToKill_Impact",
    Jiskry="Abilities/ClearAPath/FX/P_Greystone_ClearAPath_Impact",
).items():
    asset = unreal.load_asset(f"{FX}/{path}") if EAL.does_asset_exist(f"{FX}/{path}") else None
    if asset:
        particles[name] = asset
    else:
        out("CHYBI castice", name, path)
bp("/Game/Variant_Combat/Blueprints/BP_CombatGameMode", art={k: v for k, v in art.items() if v}, ui_materials=materials, particles=particles)
out("HOTOVO", len(art), "obrazku", len(particles), "castic")
