"""Postavi otevrenou mapu Lvl_World 768 x 768 m. Po zmene cisel staci spustit znovu, mapa se vytvori od zacatku."""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lowpoly import *  # noqa: E402,F403
import world_light  # noqa: E402

W = "/Game/Metin/World"
MAP = "/Game/Metin/Maps/Lvl_World"
HALF, STEP, TILES = 384, 2, 12         # metry
START, CAMP = (0.0, -200.0), (10.0, 185.0)
# japonska vesnice: pagoda stoji na kopecku se schody, hrad na hore, SPOTS = (x, y, volne misto kolem)
PAGODA, CASTLE, SHRINE, INN = (-24.0, -156.0), (150.0, -30.0), (25.0, -198.0), (-25.0, -207.0)
DOWN = (0.514, -0.858)                 # smer schodu od pagody k vesnici
FOOT = (PAGODA[0] + 25 * DOWN[0], PAGODA[1] + 25 * DOWN[1])
GROVE = (84.0, -196.0)                  # mytina se zvonickou uprostred bambusoveho lesa
HOMES = [(-9.5, -219.0), (12.0, -219.0), (30.0, -174.0)]
FORGE = (9.5, -187.5)                  # kovarna u cesty, hrac ji vidi hned po startu
POND = (-17.5, -190.0)                  # jezirko, ve kterem se zrcadli pagoda
SPOTS = [(*SHRINE, 12), (*INN, 12), (*PAGODA, 11), ((PAGODA[0] + FOOT[0]) / 2 + 2, (PAGODA[1] + FOOT[1]) / 2 - 3, 9)] + [(x, y, 10) for x, y in HOMES] + [(*POND, 8), (*FORGE, 7)]
# schodiste k hradu: vrchol na okraji nadvori, pata dole u lesa, odtud pesina na hlavni cestu
UP = (-0.89, -0.456)
TOP, BASE = [(CASTLE[0] + r * UP[0], CASTLE[1] + r * UP[1]) for r in (44, 110)]
JOIN = (32.6, -85.0)
YARD = (CASTLE[0] + 29 * UP[0], CASTLE[1] + 29 * UP[1])       # nadvori pred hradem
CASTLE_YAW = math.degrees(math.atan2(UP[1], UP[0])) - 180   # hrad ma nadvori na strane -X
CASTLE_Z = 23.0                                             # spodek modelu, zeme kolem je o 3 az 9 m vys
SPOTS += [(*GROVE, 9.5), (BASE[0], BASE[1], 9)] + [(TOP[0] + (BASE[0] - TOP[0]) * k / 6, TOP[1] + (BASE[1] - TOP[1]) * k / 6, 6) for k in range(6)]
CASTLE_GROUND = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "hrad_zem.json")))
rnd = random.Random(7)
# skalni stena na kraji a pohori za nim z make_mountains.py
HORY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zdroje", "Prevedeno", "Hory")
RIM = json.load(open(os.path.join(HORY, "kraj.json")))
# dalsi mista v kraji: jezero s rybarskou osadou, bazina, udoli padlych, kamenna souteska, spalena zem a chram tisice bran
LAKE, HAMLET = (-270.0, -205.0), (-222.0, -190.0)
SWAMP, GRAVES, GORGE, LAVA, TEMPLE = (262.0, -222.0), (-285.0, 72.0), (290.0, 100.0), (255.0, 290.0), (-62.0, 318.0)
COTTAGES = [(-236.0, -170.0), (-206.0, -205.0), (-214.0, -168.0)]
TAVERN = (-226.0, -215.0)
POOLS = [(-24.0, 12.0, 6.5), (16.0, 26.0, 8.0), (30.0, -14.0, 6.0), (-8.0, -26.0, 5.0), (-2.0, 34.0, 4.5)]      # lava: posun od LAVA a polomer
# kde stoji postavy s ukoly mimo vesnici a kupcuv rozbity vuz; smecky se jim vyhnou, ukoly z make_quests.py sem vedou
FOLK = dict(Mnich=(80.6, -192.6), Rybar=(-251.0, -199.0), Kupec=(-219.0, -200.0), Bubenik=(222.0, -200.0), Vuz=(213.0, -199.0), Duch=(-243.0, 71.0), Vyhnanec=(216.0, 238.0), Poustevnik=(-68.0, 279.0))
SPOTS += [(x, y, 10) for x, y in COTTAGES] + [(*TAVERN, 12), (*LAKE, 27), (*TEMPLE, 13)] + [(LAVA[0] + x, LAVA[1] + y, r + 3) for x, y, r in POOLS]
# vodopad ze skaly na zapadnim kraji, pod nim tunka a potok do jezera; polohu zna i M_Potok v make_nature.py
FALL = (-357.0, -190.0)
CREEK = [(-352.5, -190.0), (-338.0, -196.0), (-321.0, -192.0), (-303.0, -199.0), (-290.0, -202.0)]
SPOTS += [(-347.0, -191.0, 9), (-331.0, -194.0, 7), (-313.0, -195.0, 7)]
# rovne misto uprostred a kde uz jsou zase kopce
FLATS = [(*HAMLET, 30, 58), (*LAKE, 32, 60), (*SWAMP, 48, 82), (*GRAVES, 36, 66), (*GORGE, 32, 60), (*LAVA, 46, 82), (*TEMPLE, 24, 52)]


# --- tvar krajiny -----------------------------------------------------------------
def lattice(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1103515245) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, size, seed):
    x, y = x / size, y / size
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = lattice(ix, iy, seed) * (1 - fx) + lattice(ix + 1, iy, seed) * fx
    b = lattice(ix, iy + 1, seed) * (1 - fx) + lattice(ix + 1, iy + 1, seed) * fx
    return a * (1 - fy) + b * fy


def smooth(lo, hi, x):
    k = max(0.0, min(1.0, (x - lo) / (hi - lo)))
    return k * k * (3 - 2 * k)


def path_x(y):
    return 34 * math.sin((y + 200) / 62.0) * smooth(-200, -120, y) * (1 - smooth(120, 185, y)) + CAMP[0] * smooth(120, 185, y)


def along(x, y, a, b):
    """Vzdalenost bodu od usecky"""
    k = max(0.0, min(1.0, ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / math.dist(a, b) ** 2))
    return math.dist((x, y), (a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1])))


# cesty k novym mistum odbocuji z hlavni
ROADS = [
    [(path_x(-110), -110), (-70, -113), (-150, -150), HAMLET],
    [(path_x(-128), -128), (110, -150), (190, -192), (222, -206)],
    [(path_x(62), 62), (-130, 72), (-215, 62), (-262, 68)],
    [(path_x(75), 75), (60, 86), (150, 86), (238, 97), (272, 99)],
    [(150, 86), (188, 172), (222, 246)],
    # stezka z namesti do bambusoveho lesa a z nej na hlavni cestu
    [(8.0, -203.5), (17.0, -208.8), (30.0, -211.5), (48.0, -206.5), (66.0, -199.0), GROVE, (87.0, -176.0), (81.0, -158.0), (80.0, -141.7)],
    [(path_x(110), 110), (-60, 178), (-62, 258), (-62, 304)],     # posledni: vedou pres ni brany k chramu
]
PIECES = [(a, b, min(a[0], b[0]) - 30, max(a[0], b[0]) + 30, min(a[1], b[1]) - 30, max(a[1], b[1]) + 30) for r in ROADS for a, b in zip(r, r[1:])]


def on_path(x, y):
    main = abs(x - path_x(y)) if START[1] - 5 < y < CAMP[1] else 999.0
    # dal nez 30 m od cesty uz na presne vzdalenosti nezalezi
    far = [along(x, y, a, b) for a, b, x0, x1, y0, y1 in PIECES if x0 < x < x1 and y0 < y < y1]
    return min(main, along(x, y, TOP, BASE), along(x, y, BASE, JOIN), *(along(x, y, START, b) for b in (SHRINE, INN, FOOT)), *far)


def built(x, y, extra=0.0):
    return any(math.dist((x, y), s[:2]) < s[2] + extra for s in SPOTS)


def castle_cell(x, y, what):
    """Hodnota z mrizky kolem hradu (vyska zeme nebo dum) pro bod na mape; osa Y modelu je v Unrealu obracene"""
    a, g = math.radians(CASTLE_YAW), CASTLE_GROUND
    dx, dy = x - CASTLE[0], y - CASTLE[1]
    u = (dx * math.cos(a) + dy * math.sin(a) + g["shift"][0] + g["half"]) / g["cell"]
    v = (dx * math.sin(a) - dy * math.cos(a) + g["shift"][1] + g["half"]) / g["cell"]
    last = len(g[what]) - 1.001
    u, v = max(0.0, min(last, u)), max(0.0, min(last, v))
    i, j = int(u), int(v)
    row = [g[what][j + k][i] * (1 - u + i) + g[what][j + k][i + 1] * (u - i) for k in (0, 1)]
    return row[0] * (1 - v + j) + row[1] * (v - j)


def rim(x, y):
    u, v = min(2 * HALF / STEP - 0.001, max(0.0, (x + HALF) / STEP)), min(2 * HALF / STEP - 0.001, max(0.0, (y + HALF) / STEP))
    i, j = int(u), int(v)
    a, b = (RIM[j + k][i] * (1 - u + i) + RIM[j + k][i + 1] * (u - i) for k in (0, 1))
    return a * (1 - v + j) + b * (v - j)


def height(x, y):
    h = land(x, y)
    # rampa pod schodistem: rovna cara od nadvori k pate kopce, po stranach se ztraci do svahu
    dx, dy = x - TOP[0], y - TOP[1]
    t, side = dx * UP[0] + dy * UP[1], abs(dx * UP[1] - dy * UP[0])
    if -10 < t < 76 and side < 13:
        top, base = RAMP
        k = smooth(13, 5, side) * smooth(-10, 0, t) * smooth(76, 66, t)
        h += (top + (base - top) * max(0.0, min(1.0, t / 66)) - h) * k
    if x < -255 and abs(y - FALL[1]) < 46:
        side = abs(y - FALL[1])
        if x < FALL[0]:
            # skala nad tunkou je svisla, nahore ma koryto
            h += (max(h, 24 + 0.3 * (FALL[0] - x)) - 1.3 * smooth(3.5, 1.5, side) - h) * smooth(14, 8, side)
        else:
            out_of = min(min(along(x, y, a, b) for a, b in zip(CREEK, CREEK[1:])) - 1.7, math.dist((x, y), (FALL[0] + 4.0, FALL[1])) - 4.4)
            lake = h if h < 0 and math.dist((x, y), LAKE) < 42 else 999.0
            # udoli kolem potoka: louka se zveda pozvolna, z vody se da vsude vyjit
            h += (min(h, 0.25 + 0.05 * max(0.0, out_of)) - h) * smooth(30, 11, out_of)
            h = max(h, 0.12)
            h = min(lake, -1.15 + (h + 1.15) * smooth(-0.8, 3.4, out_of))
    return h


def land(x, y):
    hills = 13 * (noise(x, y, 95, 1) - 0.5) + 4.5 * (noise(x, y, 34, 2) - 0.5) + 0.8 * (noise(x, y, 9, 3) - 0.5)
    pagoda, castle = math.dist((x, y), PAGODA), math.dist((x, y), CASTLE)
    flat = smooth(36, 72, math.dist((x, y), START)) * smooth(24, 55, math.dist((x, y), CAMP)) * smooth(26, 48, pagoda) * smooth(48, 86, castle)
    for px, py, near, far in FLATS:
        flat *= smooth(near, far, math.dist((x, y), (px, py)))
    road = on_path(x, y)
    # za puvodnim krajem se zvedaji hory
    hills += 27 * smooth(0.50, 0.95, noise(x, y, 74, 21)) * (0.55 + 0.45 * (1 - abs(2 * noise(x, y, 23, 31) - 1))) * smooth(225, 285, max(abs(x), abs(y))) * smooth(10, 34, road)
    hills *= flat * (0.35 + 0.65 * smooth(4, 26, road))
    # u vody nesmi krajina klesnout pod hladinu
    hills += (abs(hills) - hills) * max(smooth(82, 62, math.dist((x, y), LAKE)), smooth(106, 84, math.dist((x, y), SWAMP)))
    # hora pod hradem je strma
    mound = max(0.0, 6.55 * (1 - max(0.0, pagoda - 5.5) / 19.0))
    if castle < 88:
        mound += (CASTLE_Z + castle_cell(x, y, "level")) * (1 - smooth(46, 86, castle))
    pond = 1.1 * smooth(8.0, 4.0, math.dist((x, y), POND) + 1.5 * (noise(x, y, 4, 15) - 0.5))
    mound += places(x, y, road)
    return hills + mound - pond + rim(x, y)


def places(x, y, road):
    """Tvar novych mist: jezero, kaluze v bazine, stit kolem soutesky, prohlubne s lavou a kopec s chramem"""
    d = math.dist((x, y), LAKE) + 6 * (noise(x, y, 14, 23) - 0.5)
    if d < 32:
        return -1.9 * smooth(29, 20, d)
    d = math.dist((x, y), SWAMP)
    if d < 62:
        return -0.62 * smooth(0.44, 0.62, noise(x, y, 13, 22)) * smooth(60, 46, d) * smooth(2.5, 7, road) * min(smooth(4, 10, math.dist((x, y), FOLK[k])) for k in ("Bubenik", "Vuz"))
    d = math.dist((x, y), GORGE)
    if d < 84:
        return (19 + 9 * noise(x, y, 11, 24)) * smooth(31, 43, d) * smooth(82, 58, d) * smooth(6, 19, road)
    d = math.dist((x, y), LAVA)
    if d < 62:
        return -1.2 * max(smooth(r + 1.2, r - 1.5, math.dist((x, y), (LAVA[0] + px, LAVA[1] + py))) for px, py, r in POOLS)
    d = math.dist((x, y), TEMPLE)
    return 7.0 * smooth(46, 13, d) if d < 46 else 0.0


RAMP = (land(*TOP), land(*BASE))
N = 2 * HALF // STEP
grid = [[height(-HALF + i * STEP, -HALF + j * STEP) for i in range(N + 1)] for j in range(N + 1)]


def ground(x, y):
    """Vyska presne na trojuhelniku terenu"""
    fx, fy = (x + HALF) / STEP, (y + HALF) / STEP
    i, j = max(0, min(N - 1, int(fx))), max(0, min(N - 1, int(fy)))
    fx, fy = fx - i, fy - j
    a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
    return a + (b - a) * fx + (c - b) * fy if fx > fy else a + (c - d) * fx + (d - a) * fy


def normal(i, j):
    l, r = grid[j][max(0, i - 1)], grid[j][min(N, i + 1)]
    d, u = grid[max(0, j - 1)][i], grid[min(N, j + 1)][i]
    return norm((l - r, d - u, 2.0 * STEP))


def slope(x, y):
    return normal(int((x + HALF) / STEP + 0.5), int((y + HALF) / STEP + 0.5))


def mix(a, b, k):
    return tuple(p + (q - p) * k for p, q in zip(a, b))


def color(x, y, n):
    """Vahy vrstev materialu M_Ground: R cesta, G lesni puda, B skala, zbytek trava; A = 0 spalena zem u tabora"""
    camp, lava, gorge, swamp, graves = (math.dist((x, y), p) for p in (CAMP, LAVA, GORGE, SWAMP, GRAVES))
    rock = max(smooth(0.86, 0.70, n[2]), 0.85 * smooth(44, 30, gorge) * smooth(0.3, 0.6, noise(x, y, 9, 25)))
    path = max(1 - smooth(1.8, 4.5, on_path(x, y) + 2 * (noise(x, y, 5, 8) - 0.5)), 0.75 * smooth(46, 30, camp) * noise(x, y, 11, 12), smooth(13, 8, math.dist((x, y), START) + 2 * (noise(x, y, 5, 8) - 0.5)),
               0.8 * smooth(19, 12, math.dist((x, y), YARD) + 5 * (noise(x, y, 7, 8) - 0.5)), smooth(12, 7, math.dist((x, y), HAMLET) + 3 * (noise(x, y, 5, 8) - 0.5)), smooth(11, 7, math.dist((x, y), GROVE) + 2 * (noise(x, y, 5, 8) - 0.5)),
               0.9 * smooth(16, 10, math.dist((x, y), TEMPLE)), 0.8 * smooth(44, 30, graves) * noise(x, y, 9, 12), 0.7 * smooth(60, 40, lava) * noise(x, y, 11, 12)) * (1 - rock)
    forest = max(smooth(0.42, 0.62, noise(x, y, 48, 9) + 0.12 * (noise(x, y, 7, 6) - 0.5)), 0.9 * smooth(64, 46, swamp)) * (1 - rock) * (1 - path)
    # barvy vrcholu se ukladaji v sRGB, material je cte bez prevodu
    return path ** 2.2, forest ** 2.2, rock ** 2.2, min(1 - 0.7 * smooth(75, 38, camp), 1 - 0.95 * smooth(88, 48, lava))


# --- modely -----------------------------------------------------------------------
low = lit_material("M_LowPoly", W)
soil = unreal.load_asset("/Game/Metin/Nature/M_Ground")
BARK = (0.10, 0.06, 0.035)

fire = Shape(28)
for k in range(5):
    a = k * 1.257
    fire.tube([(48 * math.cos(a), 48 * math.sin(a), 4, 8, 8), (4 * math.cos(a), 4 * math.sin(a), 58, 6, 6)], BARK, 5)

SM = {"Campfire": mesh_asset(fire, f"{W}/SM_Campfire", low, None)}

# --- nova mapa --------------------------------------------------------------------
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
settings = world.get_world_settings()
settings.set_editor_property("kill_z", -6000.0)
settings.set_editor_property("force_no_precomputed_lighting", True)


def spawn(cls, x, y, z=0.0, yaw=0.0, folder="", scale=1.0):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(x * 100, y * 100, z), unreal.Rotator(0, 0, yaw))
    if folder:
        a.set_folder_path(folder)
    if scale != 1.0:
        a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    return a


def place(mesh, x, y, yaw=0.0, scale=1.0, folder="Stavby", sink=0.0):
    a = spawn(unreal.StaticMeshActor, x, y, ground(x, y) * 100 - sink, yaw, folder, scale)
    a.static_mesh_component.set_static_mesh(mesh)
    # daleko od hrace se nekresli nic krome kopcu, pagody a hradu; nastaveni Dohled vzdalenost jeste zkrati
    a.static_mesh_component.set_editor_property("ld_max_draw_distance", 20000.0)
    return a


per = N // TILES
for ty in range(TILES):
    for tx in range(TILES):
        ox, oy = (tx + 0.5) * per * STEP - HALF, (ty + 0.5) * per * STEP - HALF
        path = f"{W}/Terrain/SM_Terrain_{tx}_{ty}"
        # BEZ_TERENU=1 vezme hotove dlazdice; jen kdyz se nezmenil tvar ani barva krajiny
        mesh = unreal.load_asset(path) if os.environ.get("BEZ_TERENU") else None
        if not mesh:
            s = Shape()
            for j in range(ty * per, (ty + 1) * per + 1):
                for i in range(tx * per, (tx + 1) * per + 1):
                    x, y, n = i * STEP - HALF, j * STEP - HALF, normal(i, j)
                    s.v.append(((x - ox) * 100, (y - oy) * 100, grid[j][i] * 100))
                    s.n.append(n)
                    s.c.append(color(x, y, n))
            w = per + 1
            for j in range(per):
                for i in range(per):
                    a, b, c, d = j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i
                    s.t += [(a, c, b), (a, d, c)]
            mesh = mesh_asset(s, path, soil, None, True)
        a = spawn(unreal.StaticMeshActor, ox, oy, 0, 0, "Teren")
        a.static_mesh_component.set_static_mesh(mesh)
        # rovina sama na sebe stin skoro nevrha, usetri se cela krajina ve stinove mape
        a.static_mesh_component.set_cast_shadow(False)
out("terrain", TILES * TILES, "tiles")

# pohori za krajem: jeden model bez stinu a kolize, tvar do hloubky dodava material M_Hory
far = json.load(open(os.path.join(HORY, "hory.json")))
s, h, n = Shape(), far["h"], len(far["h"])
spot = lambda i: (i * far["cell"] - far["size"] / 2 + far["cell"] / 8) * 100
used = {}
for j in range(n - 1):
    for i in range(n - 1):
        near, distance = max(abs(spot(i + k)) for k in (0, 1)), math.hypot(spot(i), spot(j))
        if max(near, *(abs(spot(j + k)) for k in (0, 1))) < 37500 or distance > 430000:
            continue
        q = []
        for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
            if (a, b) not in used:
                used[a, b] = len(s.v)
                s.v.append((spot(a), spot(b), h[b][a] * 100 - 600))
                s.n.append((0.0, 0.0, 1.0))
                s.c.append((1.0, 1.0, 1.0))
            q.append(used[a, b])
        s.t += [(q[0], q[2], q[1]), (q[0], q[3], q[2])]
a = spawn(unreal.StaticMeshActor, 0, 0, 0, 0, "Teren")
c = a.static_mesh_component
c.set_static_mesh(mesh_asset(s, f"{W}/SM_Hory", unreal.load_asset("/Game/Metin/Nature/M_Hory"), None))
c.set_cast_shadow(False)
c.set_collision_profile_name("NoCollision")
c.set_editor_property("affect_distance_field_lighting", False)
c.set_editor_property("affect_dynamic_indirect_lighting", False)
out("hory", len(s.v), "bodu", len(s.t), "trojuhelniku")

# neviditelne zdi za hrebenem hor
cube = unreal.load_asset("/Engine/BasicShapes/Cube")
for x, y, sx, sy in ((HALF - 6, 0, 2, 2 * HALF), (-HALF + 6, 0, 2, 2 * HALF), (0, HALF - 6, 2 * HALF, 2), (0, -HALF + 6, 2 * HALF, 2)):
    a = spawn(unreal.StaticMeshActor, x, y, 4000, 0, "Teren")
    a.static_mesh_component.set_static_mesh(cube)
    a.set_actor_scale3d(unreal.Vector(sx, sy, 160))
    a.set_actor_hidden_in_game(True)
    a.static_mesh_component.set_cast_shadow(False)

# --- svetlo a obloha ----------------------------------------------------------------
world_light.lights()
# mraky jsou nakreslene na kouli kolem sveta, viz sky_material() v make_nature.py; objemove mraky by na RX 580 staly nekolik ms
a = spawn(unreal.StaticMeshActor, 0, 0, 0, 0, "Obloha", 9000.0)
a.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Sphere"))
a.static_mesh_component.set_material(0, unreal.load_asset("/Game/Metin/Nature/M_Sky"))
a.static_mesh_component.set_collision_profile_name("NoCollision")
a.static_mesh_component.set_cast_shadow(False)

# --- vesnice na startu ------------------------------------------------------------
def nature(asset):
    """Vsechny modely jednoho balicku z make_nature.py"""
    return [m for m in map(unreal.load_asset, sorted(EAL.list_assets(f"/Game/Metin/Nature/{asset}", False))) if isinstance(m, unreal.StaticMesh)]


JP = {n: nature(n)[0] for n in ("svatyne", "hostinec", "dum", "pagoda", "torii", "lucerna", "lampion", "hrad", "metin", "kovarna", "girlanda")}
JP.update({m.get_name().split("_")[-1]: m for m in nature("doplnky") + nature("vybava")})


def face(name, x, y, target, scale=1.0, folder="Vesnice", z=None, sink=5.0):
    """Postavi model prednim prucelim k cili; priceli ma po importu smer +Y"""
    a = place(JP[name], x, y, math.degrees(math.atan2(target[1] - y, target[0] - x)) - 90, scale, folder, sink)
    if z is not None:
        a.set_actor_location(unreal.Vector(x * 100, y * 100, z * 100), False, False)
    if name == "torii":
        footings(a, x, y, scale)
    return a


def footings(gate, x, y, scale):
    """Ve svahu by nohy brany pod kopcem visely ve vzduchu: brana se zvedne skoro k horni noze a kazda, ktera nedosahne na zem, dostane kamenny sokl"""
    a = math.radians(gate.get_actor_rotation().yaw)
    legs = [(x + scale * (u * math.cos(a) - v * math.sin(a)), y + scale * (u * math.sin(a) + v * math.cos(a)), size * scale) for u in (-1.57, 1.57) for v, size in ((-1.56, 0.86), (0.0, 1.1), (1.56, 0.86))]
    soil = [ground(px, py) for px, py, _ in legs]
    if max(soil) - min(soil) < 0.12:
        return
    foot = max(ground(x, y) - 0.05, max(soil) - 0.35)
    gate.set_actor_location(unreal.Vector(x * 100, y * 100, foot * 100), False, False)
    for (px, py, size), h in zip(legs, soil):
        if h < foot + 0.05:
            low, high = h - 0.5, foot + 0.10
            block = spawn(unreal.StaticMeshActor, px, py, (low + high) * 50, gate.get_actor_rotation().yaw, "Schody")
            block.set_actor_scale3d(unreal.Vector(size, size, high - low))
            block.static_mesh_component.set_static_mesh(unreal.load_asset("/Game/Metin/Nature/SM_Stupen"))
            block.static_mesh_component.set_editor_property("ld_max_draw_distance", 20000.0)


spawn(unreal.PlayerStart, START[0], START[1], ground(*START) * 100 + 100, 90, "Start")
face("svatyne", *SHRINE, START)
face("hostinec", *INN, START)
for x, y in HOMES[:2]:
    face("dum", x, y, (x, 0))
face("dum", *HOMES[2], START)
castle = place(JP["hrad"], *CASTLE, CASTLE_YAW, 1.0, "Hrad")
castle.set_actor_location(unreal.Vector(CASTLE[0] * 100, CASTLE[1] * 100, CASTLE_Z * 100), False, False)
for a in (face("pagoda", *PAGODA, FOOT, z=6.45), castle):
    a.static_mesh_component.set_editor_property("ld_max_draw_distance", 0.0)


def path_angle(y):
    return (path_x(y + 1), y + 1)


for k in range(9):
    y = -184 + (0 if k == 0 else 7 + 4.3 * k)
    face("torii", path_x(y), y, path_angle(y), 1.35 if k == 0 else 0.95)
face("torii", *FOOT, PAGODA, 1.1)
for a, b, steps in ((START, SHRINE, (10, 14)), (START, INN, (9, 13)), (START, FOOT, (9, 14, 19))):
    d = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    for t in steps:
        for side in (-2.7, 2.7):
            x, y = a[0] + ux * t - uy * side, a[1] + uy * t + ux * side
            face("lucerna" if b != INN else "lampion", x, y, (a[0] + ux * t, a[1] + uy * t))
# brany a lucerny podel schodiste k hradu
for t in (0, 33, 68):
    face("torii", TOP[0] + UP[0] * t, TOP[1] + UP[1] * t, BASE if t < 60 else JOIN, 1.45 if t > 60 else 1.2, "Hrad")
for t in range(6, 66, 9):
    for side in (-4.2, 4.2):
        x, y = TOP[0] + UP[0] * t - UP[1] * side, TOP[1] + UP[1] * t + UP[0] * side
        face("lucerna", x, y, (TOP[0] + UP[0] * t, TOP[1] + UP[1] * t), folder="Hrad", sink=15.0)
for y in range(-136, 130, 14):
    side = 3.2 if (y // 14) % 2 else -3.2
    face("lucerna", path_x(y) + side, y, (path_x(y), y), folder="Cesta")

# drobnosti, aby namesti nebylo prazdne: (model, x, y, kam se diva); PROPS drzi dal stromy a kameny
PROPS = [("stanek", -10.0, -209.0, START), ("stanek", 10.2, -210.0, START), ("studna", 14.4, -192.2, START), ("lavicka", -9.9, -189.4, (-2.0, -196.0)), ("lavicka", 16.4, -205.6, (8.0, -200.0)),
         ("soudky", 17.0, -192.6, (6.0, -198.0)), ("soudky", -17.4, -210.6, START), ("soudky", 5.2, -213.0, START), ("bedny", -13.2, -210.6, START), ("bedny", 13.3, -211.0, START), ("bedny", 13.6, -187.2, START),
         ("praporek", 4.9, -184.6, (4.9, -200)), ("praporek", -4.3, -184.6, (-4.3, -200)), ("praporek", -14.6, -200.6, START), ("praporek", -7.8, -211.0, START), ("praporek", 7.9, -211.6, START), ("praporek", 15.6, -201.9, START),
         ("stanek", HAMLET[0] + 7.5, HAMLET[1] - 5.5, HAMLET), ("bedny", HAMLET[0] + 9.6, HAMLET[1] - 4.2, HAMLET), ("soudky", HAMLET[0] - 3.5, HAMLET[1] + 9.0, HAMLET), ("praporek", HAMLET[0] + 5.2, HAMLET[1] - 7.4, HAMLET), ("studna", HAMLET[0] - 1.0, HAMLET[1] - 9.0, HAMLET)]
# totez mimo vesnici; beside() = u metru od bodu ve smeru k cili a v metru stranou
def beside(spot, target, u, v):
    a = math.atan2(target[1] - spot[1], target[0] - spot[0])
    return spot[0] + u * math.cos(a) - v * math.sin(a), spot[1] + u * math.sin(a) + v * math.cos(a)


WEST = (66.0, -199.0)                   # odkud se do lesa prichazi z vesnice
PROPS += [("zvon", *GROVE, WEST), ("kadidlo", *beside(GROVE, WEST, 4.4, -2.6), WEST), ("kaplicka", *beside(GROVE, WEST, -6.8, 2.6), GROVE), ("jizo", *beside(GROVE, WEST, -5.0, 5.6), GROVE), ("lavicka", *beside(GROVE, WEST, 0.5, -6.8), GROVE),
          ("tabulky", *beside(GROVE, WEST, -6.4, -2.4), GROVE), ("jizo", 57.4, -199.4, (57, -203)), ("smerovnik", 83.6, -144.6, (78, -138)), ("smerovnik", 13.0, -204.4, (8, -200))]
# hrad: nadvori s cvicistem, veze a praporce u schodiste
PROPS += [(n, *beside(YARD, TOP, u, v), t) for n, u, v, t in (
    ("buben", 9.0, 10.0, YARD), ("buben", 9.0, -10.0, YARD), ("stojan", -4.0, 12.5, YARD), ("stojan", 0.0, 13.0, YARD), ("stojan", 4.0, -12.5, YARD), ("panak", 1.0, -9.5, YARD), ("panak", -2.0, -10.5, YARD), ("panak", -5.0, -10.5, YARD),
    ("terc", -9.0, -7.0, YARD), ("terc", -9.5, -4.5, YARD), ("bedny", 7.0, 12.5, YARD), ("soudky", 12.0, 9.0, YARD), ("lavicka", -7.5, 8.5, YARD), ("praporek", 13.5, 5.6, BASE), ("praporek", 13.5, -5.6, BASE), ("praporek", -9.5, 3.6, TOP), ("praporek", -10.5, -1.6, TOP))]
PROPS += [("praporek", *beside(TOP, BASE, t, v), BASE) for t in (11, 29, 47) for v in (-6.0, 6.0)] + [("vez", *beside(BASE, JOIN, 5.0, v), JOIN) for v in (-8.5, 8.5)] + [("stojan", *beside(BASE, JOIN, 6.5, 5.0), JOIN), ("bedny", *beside(BASE, JOIN, 7.0, -5.2), JOIN)]
# skreti tabor: palisada po obloucich, mezi nimi se da projit, totemy, klece a ukradene zbozi
SOUTH = (CAMP[0], CAMP[1] - 60)
PROPS += [("palisada", CAMP[0] + 37.5 * math.cos(a), CAMP[1] + 37.5 * math.sin(a), (CAMP[0] + 90 * math.cos(a), CAMP[1] + 90 * math.sin(a))) for a in (1.5 * math.pi + 0.44 + arc * 0.785 + k * 0.0805 for arc in range(7) for k in range(6))]
PROPS += [(n, *beside(CAMP, SOUTH, u, v), t) for n, u, v, t in (
    ("totem", 37.0, 5.2, SOUTH), ("totem", 37.0, -5.2, SOUTH), ("totem", -8.0, 9.5, CAMP), ("totem", -8.0, -9.5, CAMP), ("klec", 6.0, 19.0, CAMP), ("klec", 3.0, 20.5, CAMP), ("klec", -14.0, -17.0, CAMP), ("stojan", 14.0, 12.0, CAMP),
    ("stojan", 15.0, -13.0, CAMP), ("buben", -5.0, 13.0, CAMP), ("buben", -5.0, -13.0, CAMP), ("bedny", 9.0, -18.0, CAMP), ("soudky", 1.0, 21.0, CAMP), ("bedny", -12.0, 20.0, CAMP), ("zastava", 30.0, 4.4, SOUTH), ("zastava", 30.0, -4.4, SOUTH), ("zastava", 10.0, 24.0, CAMP), ("zastava", 10.0, -24.0, CAMP))]
# chram tisice bran: uprostred je volno pro souboj s Kirinem
GATES = (TEMPLE[0], TEMPLE[1] - 60)
PROPS += [(n, *beside(TEMPLE, GATES, u, v), t) for n, u, v, t in (
    ("zvon", 11.0, 17.0, TEMPLE), ("tabulky", 8.0, -14.5, TEMPLE), ("tabulky", 11.5, -14.5, TEMPLE), ("kadidlo", 6.5, 6.0, GATES), ("kadidlo", 6.5, -6.0, GATES), ("lavicka", 17.0, -15.0, TEMPLE), ("jizo", 20.0, 12.5, TEMPLE), ("jizo", 27.0, -5.4, (TEMPLE[0], TEMPLE[1] - 27)),
    ("jizo", 41.0, 5.4, (TEMPLE[0], TEMPLE[1] - 41)), ("praporek", 23.0, 5.0, GATES), ("praporek", 23.0, -5.0, GATES), ("praporek", 8.0, 10.0, GATES), ("praporek", 8.0, -10.0, GATES), ("soudky", 3.0, 13.0, TEMPLE))]
# udoli padlych, jezero, bazina a rozcesti
PROPS += [("zastava", *beside(GRAVES, (0, 72), 6 + 25 * ((k * 0.37) % 1), -26 + 4.8 * k), GRAVES) for k in range(12)] + [("jizo", -246.0, 62.6, (-246, 66)), ("kaplicka", -239.0, 74.6, (-243, 68))]
PROPS += [("klec", 226.0, -196.6, (222, -200)), ("smerovnik", 218.6, 236.0, (222, 246))]
for r, k in ((0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (6, 0)):
    a, b = ROADS[r][k], ROADS[r][k + 1]
    PROPS.append(("smerovnik", *beside(a, b, 5.0, 4.0), a))
for a, b, t in ((ROADS[0][1], ROADS[0][2], 30.0), (ROADS[1][1], ROADS[1][2], 25.0), (ROADS[2][0], ROADS[2][1], 60.0), (ROADS[3][2], ROADS[3][3], 30.0)):
    PROPS += [("kaplicka", *beside(a, b, t, 4.6), beside(a, b, t, 0)), ("jizo", *beside(a, b, t + 2.6, 4.4), beside(a, b, t + 2.6, 0))]
# nic nesmi stat ve zdi hradu nebo ve strmem svahu
PROPS = [p for p in PROPS if not (math.dist(p[1:3], CASTLE) < 50 and castle_cell(p[1], p[2], "house") > 0) and slope(p[1], p[2])[2] > (0.93 if p[0] in ("vez", "zvon", "stojan", "tabulky") else 0.84)]
FAR = dict(vez=26000.0, zvon=20000.0, totem=16000.0, palisada=16000.0)
DEEP = dict(palisada=48.0, smerovnik=30.0, zvon=6.0, vez=6.0)
for name, x, y, target in PROPS:
    face(name, x, y, target, folder="Doplnky", sink=DEEP.get(name, 2.0)).static_mesh_component.set_editor_property("ld_max_draw_distance", FAR.get(name, 11000.0))
out("doplnky", len(PROPS))
# brany a lucerny na stezce bambusovym lesem
for a, b in ((WEST, GROVE), ((81.0, -158.0), (87.0, -176.0))):
    face("torii", *a, b, 0.85, "Bambusovy les")
for k, (a, b) in enumerate(zip(ROADS[5][2:-1], ROADS[5][3:])):
    for t in range(6, int(math.dist(a, b)) - 3, 9):
        x, y = beside(a, b, t, 2.5 if (k + t // 9) % 2 else -2.5)
        if math.dist((x, y), GROVE) > 9:
            face("lucerna", x, y, beside(a, b, t, 0), 0.9, "Bambusovy les").static_mesh_component.set_editor_property("ld_max_draw_distance", 9000.0)
# girlandy s lampiony pres cesty; svetlo je jen jedno na celou radu a nevrha stin
for x, y, target in ((path_x(-191), -191.0, (0, -170)), (-6.7, -201.9, INN), (6.8, -199.5, SHRINE), (HAMLET[0] + 9.0, HAMLET[1] + 5.0, HAMLET), (*beside(GROVE, WEST, 9.0, 0.0), GROVE), (*beside(YARD, TOP, 10.5, 0.0), YARD)):
    face("girlanda", x, y, target, sink=2.0)


def yard(x, y, target, side, front, back, gap):
    """Bambusovy plot kolem domu, vpredu branka; vynecha mista, kde vede cesta nebo neco stoji"""
    a = math.atan2(target[1] - y, target[0] - x)
    f, r = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    line = [(front, k * 2 - side + 1, 0) for k in range(side) if abs(k * 2 - side + 1) > gap] + [(k * 2 - back + 1, s * side, 90) for s in (-1, 1) for k in range((front + back) // 2)]
    for u, v, turn in line:
        px, py = x + f[0] * u + r[0] * v, y + f[1] * u + r[1] * v
        if on_path(px, py) > 3.4 and all(math.dist((px, py), p[1:3]) > 2.2 for p in PROPS) and math.dist((px, py), POND) > 8.5 and all(math.dist((px, py), q) > 1.4 for q in fences):
            fences.append((px, py))
            place(JP["plot"], px, py, math.degrees(a) - 90 + turn, 1.0, "Vesnice", 6).static_mesh_component.set_editor_property("ld_max_draw_distance", 9000.0)


fences = []
for x, y in HOMES[:2]:
    yard(x, y, (x, 0), 9, 7, 7, 2.5)
yard(*HOMES[2], START, 9, 7, 7, 2.5)
for x, y in COTTAGES:
    yard(x, y, HAMLET, 9, 7, 7, 2.5)
# podel cesty s branami
for k in range(9):
    for side in (-5.4, 5.4):
        y = -181.0 + 2.03 * k
        if math.dist((path_x(y) + side, y), FORGE) > 6.5 and math.dist((path_x(y) + side, y), FOOT) > 6:
            place(JP["plot"], path_x(y) + side, y, 90, 1.0, "Vesnice", 6).static_mesh_component.set_editor_property("ld_max_draw_distance", 9000.0)

# okvetni listky ve vzduchu: jeden model, ktery material rozhazi kolem kamery; hranice musi byt velke, jinak by zmizel za zady
air = Shape(3)
for k in range(260):
    seed, n = (air.rnd.random(), air.rnd.random(), air.rnd.random(), 1.0), len(air.v)
    s = air.rnd.uniform(1.0, 1.7)
    air.v += [(-1.5 * s, 0, 0), (0.2 * s, -0.95 * s, 0), (1.5 * s, 0, 0), (0.2 * s, 0.95 * s, 0)]
    air.n += [(0, 0, 1)] * 4
    air.c += [seed] * 4
    air.t += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
a = spawn(unreal.StaticMeshActor, *START, ground(*START) * 100, 0, "Vesnice")
a.set_actor_label("Listky")
c = a.static_mesh_component
c.set_static_mesh(mesh_asset(air, f"{W}/SM_Listky", unreal.load_asset("/Game/Metin/Nature/M_Petals")))
c.set_collision_profile_name("NoCollision")
c.set_cast_shadow(False)
c.set_editor_property("bounds_scale", 4000.0)

# jiskry u lavy a skretiho ohne: tentyz model, jiny material
a = spawn(unreal.StaticMeshActor, *CAMP, ground(*CAMP) * 100, 0, "Skreti tabor")
a.set_actor_label("Jiskry")
c = a.static_mesh_component
c.set_static_mesh(unreal.load_asset(f"{W}/SM_Listky"))
c.set_material(0, unreal.load_asset("/Game/Metin/Nature/M_Embers"))
c.set_collision_profile_name("NoCollision")
c.set_cast_shadow(False)
c.set_editor_property("bounds_scale", 4000.0)

# jezirko: hladina 30 cm pod brehem, kolem kameny
def lamp(x, y, z, power, radius, color=(255, 150, 60)):
    c = spawn(unreal.PointLight, x, y, z, 0, "Svetla").point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity=power, attenuation_radius=radius, light_color=unreal.Color(r=color[0], g=color[1], b=color[2], a=255), cast_shadows=False, max_draw_distance=6000.0, max_distance_fade_range=1000.0).items():
        c.set_editor_property(k, v)


def sheet(x, y, size, material, folder="Voda"):
    """Hladina 30 cm pod brehem, okolni teren ji sam orizne"""
    a = place(unreal.load_asset("/Engine/BasicShapes/Plane"), x, y, 0, size, folder)
    a.set_actor_location(unreal.Vector(x * 100, y * 100, -30), False, False)
    a.static_mesh_component.set_material(0, material)
    # jen profil prezije ulozeni; set_collision_enabled Unreal pri nacteni mapy prepise kolizi modelu a po vode by se chodilo
    a.static_mesh_component.set_collision_profile_name("NoCollision")
    a.static_mesh_component.set_cast_shadow(False)
    return a


def fence(name, spot, count, reach, bay=None):
    """Do vody se nechodi: neviditelna zidka vede po brehu, kamera i mec skrz ni projdou. bay(uhel) = o kolik metru ustoupi do vody, treba kolem mola"""
    shore, ring = Shape(1), []
    for k in range(count):
        a = k * 2 * math.pi / count
        # kde usti potok, breh neni: zidka ho prehradi ve vzdalenosti reach
        r = next((r / 10 for r in range(15, reach * 10) if ground(spot[0] + r / 10 * math.cos(a), spot[1] + r / 10 * math.sin(a)) > -0.28), reach) - (bay(a) if bay else 0.0)
        ring.append((r * math.cos(a) * 100, r * math.sin(a) * 100))
    for a, b in zip(ring, ring[1:] + ring[:1]):
        # kazda strana ma vlastni body; trojuhelnik na tychz bodech obracene Unreal odmitne a zidka by drzela jen z jedne strany
        for side in (-1, 1):
            q = len(shore.v)
            for p, z in ((a, -200), (b, -200), (b, 300), (a, 300)):
                shore.v.append((*p, z))
                shore.n.append(norm((side * (a[0] + b[0]), side * (a[1] + b[1]), 0.0)))
                shore.c.append((0, 0, 0, 1))
            shore.t += [(q, q + 1, q + 2), (q, q + 2, q + 3)] if side < 0 else [(q + 2, q + 1, q), (q + 3, q + 2, q)]
    bank = spawn(unreal.StaticMeshActor, *spot, 0, 0, "Voda")
    bank.static_mesh_component.set_static_mesh(mesh_asset(shore, f"{W}/{name}", low, None, True))
    bank.static_mesh_component.set_collision_profile_name("BlockAll")
    bank.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
    bank.static_mesh_component.set_cast_shadow(False)
    bank.set_actor_hidden_in_game(True)


WATER = unreal.load_asset("/Game/Metin/Nature/M_Water")
# potok: pruh hladiny od skaly k hladine jezera (ta zacina na x = -302), teren ho orizne podle koryta
a = sheet(-329.5, -194.0, 1, unreal.load_asset("/Game/Metin/Nature/M_Potok"))
a.set_actor_scale3d(unreal.Vector(55, 26, 1))
brink = ground(FALL[0] - 3, FALL[1]) * 100 + 25
fall = Shape(3)
for layer, (width, reach_out, back) in enumerate(((1.9, 1.7, 0.0), (1.35, 2.3, 0.25))):
    rows, cols, first = 26, 9, len(fall.v)
    for r in range(rows):
        k = max(0.0, (r - 4) / (rows - 5))              # prvni ctyri rady tecou po hrane, pak voda pada po parabole
        for q in range(cols):
            s = 2 * q / (cols - 1) - 1
            x = -320 + 80 * r if r < 4 else reach_out * 100 * math.sqrt(k)
            fall.v.append((x - 100 * back + 18 * math.cos(s * 5 + layer) * k - 30 * s * s * k, s * 100 * width * (1 + 0.9 * k), -(brink + 60) * k + (8 if r < 4 else 0)))
            fall.n.append(norm((0.55, 0.25 * s, 0.8 - 0.5 * k)))
            fall.c.append((1, 1, 1))
    for r in range(rows - 1):
        for q in range(cols - 1):
            o = first + r * cols + q
            fall.t += [(o, o + 1, o + cols + 1), (o, o + cols + 1, o + cols)]
a = spawn(unreal.AmbientSound, FALL[0] + 3, FALL[1], 200, 0, "Voda")
a.audio_component.set_sound(unreal.load_asset("/Game/Metin/Sounds/S_Vodopad"))
a.audio_component.set_editor_property("volume_multiplier", 0.55)
a = spawn(unreal.StaticMeshActor, FALL[0] - 0.6, FALL[1], brink, 0, "Voda")
a.static_mesh_component.set_static_mesh(mesh_asset(fall, f"{W}/SM_Vodopad", unreal.load_asset("/Game/Metin/Nature/M_Vodopad"), None))
a.static_mesh_component.set_collision_profile_name("NoCollision")
a.static_mesh_component.set_editor_property("affect_distance_field_lighting", False)
for x, y, z, size in ((1.6, 0.0, 1.6, 6.5), (2.6, 1.6, 1.0, 5.0), (3.0, -1.8, 1.2, 5.5), (4.6, 0.3, 0.8, 7.0)):
    a = spawn(unreal.StaticMeshActor, FALL[0] + x, FALL[1] + y, z * 100, 0, "Voda")
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    c.set_material(0, unreal.load_asset("/Game/Metin/Nature/M_Triste"))
    c.set_collision_profile_name("NoCollision")
    c.set_cast_shadow(False)
    c.set_editor_property("affect_distance_field_lighting", False)
    # ploska stoji a kouka po proudu, k hraci na brehu
    a.set_actor_rotation(unreal.Rotator(roll=90, pitch=0, yaw=90 + 14 * y), False)
    a.set_actor_scale3d(unreal.Vector(size, size * 0.8, 1))
sheet(*POND, 18, WATER)
fence("SM_Shore", POND, 32, 12)
STONES = nature("rock_moss_set_01")
for k in range(15):
    a = k * 2 * math.pi / 15 + rnd.uniform(-0.15, 0.15)
    place(STONES[k % len(STONES)], POND[0] + 6.6 * math.cos(a), POND[1] + 6.6 * math.sin(a), rnd.uniform(0, 360), rnd.uniform(0.45, 0.95), "Vesnice", 12)
for t in (9, 13):
    d = math.dist(START, INN)
    lamp(START[0] + (INN[0] - START[0]) / d * t, START[1] + (INN[1] - START[1]) / d * t, 190, 90.0, 650.0)


def flame(x, y, z, size):
    for yaw in (0, 90):
        a = spawn(unreal.StaticMeshActor, x, y, z + size * 50, yaw, "Skreti tabor")
        c = a.static_mesh_component
        c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
        c.set_material(0, unreal.load_asset("/Game/Metin/Nature/M_Flame"))
        c.set_collision_profile_name("NoCollision")
        c.set_cast_shadow(False)
        # ploska lezi, roll 90 ji postavi
        a.set_actor_rotation(unreal.Rotator(roll=90, pitch=0, yaw=yaw), False)
        a.set_actor_scale3d(unreal.Vector(size * 0.8, size, 1))


# --- zaber uvodni obrazovky, kamera se kolem nej ve hre pomalu pohupuje
a = spawn(unreal.CameraActor, 3, -208, ground(3, -208) * 100 + 450, 0, "Start")
a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(a.get_actor_location(), unreal.Vector(-300, -16500, ground(-3, -165) * 100 + 560)), False)
a.camera_component.set_editor_property("constrain_aspect_ratio", False)
a.tags = ["Uvod"]


# --- kovarna z prepare_japan.py, v ni kovar z prepare_smith.py kuje na kovadline
forge = face("kovarna", *FORGE, START)
TURN = forge.get_actor_rotation().yaw


def inside(x, y):
    """Misto v kovarne v metrech, x doprava pri pohledu zepredu, y od stredu dozadu"""
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    return FORGE[0] + x * c + y * s, FORGE[1] + x * s - y * c


FLOOR = ground(*FORGE) * 100 + 7
a = spawn(unreal.Smith, *inside(0.35, -0.35), FLOOR + 90, TURN + 90, "Vesnice")
a.get_editor_property("mesh").set_skeletal_mesh_asset(unreal.load_asset("/Game/Metin/World/SK_Kovar"))
a.set_editor_property("idle", unreal.load_asset("/Game/Metin/World/A_Kovani"))
a.set_editor_property("strikes", [1.1, 2.2, 3.3])
for k, v in dict(id="Kovar", title="Kovář Tetsuo", greeting="Oheň hoří, kovadlina čeká. Co ti mám vylepšit?", forge=True).items():
    a.set_editor_property(k, v)
GREY = "/Game/ParagonGreystone/Characters/Heroes/Greystone"
VILLAGERS = "/Game/Metin/Villagers"
head = lambda who: unreal.SmithPart(unreal.load_asset(f"{VILLAGERS}/SK_Hlava_{who}"), [])          # make_heads.py
a.set_editor_property("parts", [head("Kovar")])
a.set_editor_property("talk_idle", unreal.load_asset(f"{GREY}/Animations/Idle"))
a.set_editor_property("shape", unreal.FaceShape(build=1))
# kovadlina je zvednuta na 88 cm, tam kovarovi dopada kladivo
a = place(unreal.load_asset("/Game/Metin/Loot/SM_Kovadlina"), *inside(0.35, -1.01), TURN, 1.22, "Vesnice")
a.set_actor_location(unreal.Vector(a.get_actor_location().x, a.get_actor_location().y, FLOOR), False, False)
flame(*inside(1.45, 0.95), FLOOR + 62, 0.62)
lamp(*inside(1.35, 0.55), FLOOR + 110, 34.0, 750.0, (255, 110, 35))
lamp(*inside(-0.9, -1.0), FLOOR + 215, 14.0, 520.0, (255, 170, 95))


# --- skreti tabor: zriceniny chramu, ohen a pochodne ----------------------------------
RUINS = "/Game/ParagonProps/Monolith/Ruins/Meshes/"


def ruin(name, x, y, yaw, scale=1.0, sink=0.0):
    # vlastni kopie: mesh z balicku nema kolizi a ulozit ho nejde (engine pri tom spadne)
    full = f"{W}/Ruins/SM_{name}"
    m = unreal.load_asset(full) if EAL.does_asset_exist(full) else None
    if not m:
        m = EAL.duplicate_asset(RUINS + name, full)
        m.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(m, False)
    return place(m, x, y, yaw, scale, "Skreti tabor", sink)


def statue(x, y, yaw):
    # bez podstavce by socha stala na spicce
    ruin("MonoStatueBase", x, y, yaw)
    ruin("MonoStatue_Damaged", x, y, yaw)


place(SM["Campfire"], *CAMP, 0, 1.6, "Skreti tabor")
for k in range(9):
    a = k * 0.698
    place(STONES[k % len(STONES)], CAMP[0] + 1.5 * math.cos(a), CAMP[1] + 1.5 * math.sin(a), k * 70, 0.35, "Skreti tabor", 5)
flame(*CAMP, ground(*CAMP) * 100 + 10, 3.4)
lamp(*CAMP, ground(*CAMP) * 100 + 220, 700.0, 1600.0, (255, 120, 40))
for k in range(22):
    a = k * 2 * math.pi / 22
    if abs((a - 1.5 * math.pi + math.pi) % (2 * math.pi) - math.pi) > 0.3:
        x, y, yaw = CAMP[0] + 33 * math.cos(a), CAMP[1] + 33 * math.sin(a), math.degrees(a) + 90
        if k % 4 == 3:
            ruin("JungleRubblePile_A", x, y, yaw, 1.3, 20)
        else:
            ruin("JungleWall_02A", x, y, yaw + rnd.uniform(-5, 5), rnd.uniform(0.9, 1.15), rnd.choice((30, 70, 150)))
for side in (-6, 6):
    statue(CAMP[0] + side, CAMP[1] - 33, 180)
for k, name in enumerate(("JungleCamp_White", "JungleCamp_Green", "JungleCamp_White")):
    a = 0.5 + k * 1.07
    ruin(name, CAMP[0] + 17 * math.cos(a), CAMP[1] + 17 * math.sin(a), math.degrees(a) + 90)
for k in range(6):
    a = 0.1 + k * 1.047
    ruin(f"JunglePillarBlockPiece_Combined{'ABC'[k % 3]}", CAMP[0] + 24 * math.cos(a), CAMP[1] + 24 * math.sin(a), k * 77, 1.0, -70)

# --- kameny Yamur: (x, y, level, jmeno, monstra ve vlnach, mec, sance) -----------------
stones = [
    (-66, -132, 2, "Vlčí kámen Yamur", ["Wolf"], "Moon", 0.25),
    (62, -112, 3, "Kančí kámen Yamur", ["Wolf", "Boar"], "Moon", 0.35),
    (-95, -70, 5, "Divoký kámen Yamur", ["Boar", "AlphaWolf"], "Moon", 0.5),
    (58, -34, 6, "Tygří kámen Yamur", ["Tiger", "AlphaWolf"], "Moon", 0.6),
    (-70, 30, 7, "Medvědí kámen Yamur", ["Bear", "Tiger"], "Greatsword", 0.25),
    (118, 62, 9, "Temný kámen Yamur", ["Bear", "Orc"], "Greatsword", 0.4),
    (-120, 105, 10, "Skřetí kámen Yamur", ["Orc", "OrcFighter"], "Greatsword", 0.5),
    (72, 150, 12, "Krvavý kámen Yamur", ["OrcFighter", "Orc"], "Greatsword", 0.7),
    (-262, -128, 5, "Vodní kámen Yamur", ["Wolf", "Boar"], "Moon", 0.5),
    (292, -196, 9, "Bažinný kámen Yamur", ["Raptor"], "Greatsword", 0.4),
    (-306, 92, 14, "Kámen padlých Yamur", ["Samurai"], "Greatsword", 0.7),
    (306, 118, 16, "Kamenný kámen Yamur", ["Golem"], "Greatsword", 0.8),
    (293, 305, 19, "Ohnivý kámen Yamur", ["Demon"], "Greatsword", 1.0),
]
for x, y, level, name, monsters, weapon, chance in stones:
    a = spawn(unreal.MetinStone, x, y, ground(x, y) * 100, rnd.uniform(0, 360), "Yamur", 1.0 + level * 0.02)
    a.get_editor_property("mesh").set_static_mesh(JP["metin"])
    for k, v in dict(stone_name=name, level=level, wave_monsters=monsters, wave_size=3 + level // 4, xp=120 * level, yang=130 * level, weapon_drop=weapon, weapon_drop_chance=chance).items():
        a.set_editor_property(k, v)

# --- smecky: cim dal od vesnice, tim silnejsi ----------------------------------------
packs = []


def pack(x, y, monster, level, count, radius=450.0, respawn=25.0):
    a = spawn(unreal.MonsterPack, x, y, ground(x, y) * 100, 0, "Smecky")
    for k, v in dict(monster=monster, level=level, count=count, radius=radius, respawn_delay=respawn).items():
        a.set_editor_property(k, v)
    packs.append((x, y))


# (stred, polomer, monstrum, level, pocet, rozestup)
haunts = [(SWAMP, 58, "Raptor", 8, 4, 27), (GRAVES, 44, "Samurai", 13, 4, 24), (GORGE, 27, "Golem", 15, 2, 17), (LAVA, 62, "Demon", 18, 4, 29)]
zones = [(125, ["Wolf"], 5), (190, ["Boar", "AlphaWolf", "Wolf"], 4), (260, ["Tiger", "Bear", "Boar"], 4), (330, ["Bear", "Orc", "Tiger"], 4), (999, ["Orc", "OrcFighter"], 4)]
seen = {}
for x, y, level, monster, count in ((10, -139, 1, "Wolf", 4), (37, -150, 1, "Wolf", 4)):
    pack(x, y, monster, level, count)
for spot, radius, monster, level, count, gap in haunts:
    mine = []
    for _ in range(600):
        a, r = rnd.uniform(0, 2 * math.pi), radius * math.sqrt(rnd.random())
        x, y = spot[0] + r * math.cos(a), spot[1] + r * math.sin(a)
        if len(mine) < 9 and all(math.dist((x, y), p) > 24 for p in FOLK.values()) and all(math.dist((x, y), p) > gap for p in mine) and on_path(x, y) > 5 and not built(x, y, 2) and slope(x, y)[2] > 0.88 and all(math.dist((x, y), s[:2]) > 13 for s in stones):
            mine.append((x, y))
            pack(x, y, monster, level + len(mine) % 3, count, 380)
    out("doupe", monster, len(mine))
# vladci novych mist; pred kazdym je volno, aby se dalo uhybat
for (x, y), monster, level in (((GRAVES[0] - 26, GRAVES[1] - 14), "Shogun", 17), ((LAVA[0] + 6, LAVA[1] + 4), "FireLord", 22), ((TEMPLE[0], TEMPLE[1] - 13), "Kirin", 20)):
    pack(x, y, monster, level, 1, 50, 180)
for _ in range(9000):
    x, y = rnd.uniform(-332, 332), rnd.uniform(-332, 332)
    d = math.dist((x, y), START)
    # za vesnici je volno: hrac tam jen prochazi a kazda bdici smecka stoji vykon
    if d < (72 if y < -160 else 55) or math.dist((x, y), CAMP) < 48 or math.dist((x, y), CASTLE) < 80 or built(x, y, 12) or slope(x, y)[2] < 0.88:
        continue
    if any(math.dist((x, y), h[0]) < h[1] + 24 for h in haunts) or math.dist((x, y), TEMPLE) < 48 or math.dist((x, y), HAMLET) < 42 or math.dist((x, y), GROVE) < 62 or any(math.dist((x, y), p) < 24 for p in FOLK.values()):
        continue
    if any(math.dist((x, y), p) < 40 for p in packs) or any(math.dist((x, y), s[:2]) < 26 for s in stones):
        continue
    kinds, count = next((k, c) for limit, k, c in zones if d < limit)
    kind = kinds[seen.get(kinds[0], 0) % len(kinds)]
    seen[kinds[0]] = seen.get(kinds[0], 0) + 1
    level = max(1, round(1 + (d - 60) / 370 * 11)) + (1 if d > 420 else 0)
    pack(x, y, kind, level, 3 if kind == "AlphaWolf" else count)
for k in range(3):
    a = 0.9 + k * 2.1
    pack(CAMP[0] + 12 * math.cos(a), CAMP[1] + 12 * math.sin(a), "OrcFighter", 12, 3, 300)
pack(CAMP[0], CAMP[1] + 7, "OrcChief", 14, 1, 50, 120)
out("packs", len(packs))


# --- stromy, kameny a trava ----------------------------------------------------------
def scatter(name, mesh, items, cull, shadow, collide, first_lod=0):
    a = spawn(unreal.Scatter, 0, 0, 0, 0, "Priroda")
    a.set_actor_label(name)
    c = a.get_editor_property("instances")
    c.set_static_mesh(mesh)
    c.set_cast_shadow(shadow)
    # stromy z balicku maji zblizka 60 000 trojuhelniku, hra zacina az druhym stupnem
    c.set_editor_property("override_min_lod", first_lod > 0)
    c.set_editor_property("min_lod", first_lod)
    c.set_editor_property("instance_start_cull_distance", int(cull * 85))
    c.set_editor_property("instance_end_cull_distance", int(cull * 100))
    if not collide:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        a.set_editor_property("thin_out_on_low_quality", True)
    c.add_instances(items, False, True)
    out(name, c.get_instance_count())


def item(x, y, scale, sink=0.0, tilt=False):
    r = unreal.Rotator(0, 0, rnd.uniform(0, 360))
    if tilt:
        n = slope(x, y)
        up = unreal.Vector(*n)
        r = unreal.MathLibrary.make_rot_from_zx(up, unreal.MathLibrary.get_forward_vector(r))
    return unreal.Transform(location=[x * 100, y * 100, ground(x, y) * 100 - sink], rotation=r, scale=[scale] * 3)


def fill(count, spot, limit, test, scale, sink=0.0, tilt=False, squash=1.0):
    """Nahodne rozhazi az count kusu tam, kde test(x, y) plati"""
    items = []
    for _ in range(count * 40):
        if len(items) == count:
            break
        x, y = spot[0] + rnd.uniform(-limit, limit), spot[1] + rnd.uniform(-limit, limit)
        if max(abs(x), abs(y)) < HALF - 9 and test(x, y):
            t = item(x, y, rnd.uniform(*scale), sink, tilt)
            t.scale3d = unreal.Vector(t.scale3d.x * squash, t.scale3d.y * squash, t.scale3d.z)
            items.append(t)
            taken.setdefault((int(x // 10), int(y // 10)), []).append((x, y))
    return items


NATURE, KITE, ROCKS = "/Game/Metin/Nature", "/Game/KiteDemo/Environments/Foliage", "/Game/ParagonProps/Monolith/Rocks/Meshes"
taken = {}                              # po ctvercich 10 x 10 m, aby se neprochazely vsechny kusy na mape
forest = lambda x, y: noise(x, y, 48, 9)
clear = lambda x, y, gap: all(abs(x - p[0]) > gap or abs(y - p[1]) > gap for i in range(-1, 2) for j in range(-1, 2) for p in taken.get((int(x // 10) + i, int(y // 10) + j), ()))
in_castle = lambda x, y: math.dist((x, y), CASTLE) < 50 and castle_cell(x, y, "house") > 0
open_ground = lambda x, y, path: on_path(x, y) > path and not built(x, y) and all(abs(x - p[1]) > 3 or abs(y - p[2]) > 3 for p in PROPS) and not in_castle(x, y) and math.dist((x, y), CAMP) > 42 and bare(x, y) and all(math.dist((x, y), s[:2]) > 9 for s in stones)
# pod hladinou; jinde muze byt udoli i nize a voda v nem neni
wet = lambda x, y: ground(x, y) < -0.22 and (math.dist((x, y), LAKE) < 45 or math.dist((x, y), SWAMP) < 70 or math.dist((x, y), POND) < 9 or (x < -296 and abs(y - FALL[1]) < 16))
# kde nic neroste: spalena zem, dno soutesky a namesti
bare = lambda x, y: math.dist((x, y), LAVA) > 74 and math.dist((x, y), GORGE) > 44 and math.dist((x, y), HAMLET) > 13 and math.dist((x, y), TEMPLE) > 24 and math.dist((x, y), GRAVES) > 34
no_pack = lambda x, y: all(math.dist((x, y), p) > 7 for p in packs)

# kamenne schody na kopecek k pagode: kazdy stupen jsou tri kvadry vedle sebe
steps = []
for k in range(33):
    d = 24.5 - 0.58 * k
    for side in (-1.16, 0, 1.16):
        x, y = PAGODA[0] + DOWN[0] * d - DOWN[1] * side, PAGODA[1] + DOWN[1] * d + DOWN[0] * side
        steps.append(unreal.Transform(location=[x * 100, y * 100, ground(x, y) * 100 - 15 + rnd.uniform(-1, 1)],
                                      rotation=unreal.Rotator(0, 0, math.degrees(math.atan2(DOWN[1], DOWN[0])) + 90 + rnd.uniform(-1.2, 1.2) + 180 * rnd.randrange(2)), scale=[1.13, 0.64, 0.5]))
# schodiste k hradu je sirsi, pet kvadru vedle sebe
for k in range(int(66 / 0.58)):
    d = 0.58 * k + 0.3
    for side in (-2.32, -1.16, 0, 1.16, 2.32):
        x, y = TOP[0] + UP[0] * d - UP[1] * side, TOP[1] + UP[1] * d + UP[0] * side
        steps.append(unreal.Transform(location=[x * 100, y * 100, ground(x, y) * 100 - 15 + rnd.uniform(-1, 1)],
                                      rotation=unreal.Rotator(0, 0, math.degrees(math.atan2(UP[1], UP[0])) + 90 + rnd.uniform(-1.2, 1.2) + 180 * rnd.randrange(2)), scale=[1.13, 0.64, 0.5]))
scatter("Schody", unreal.load_asset(f"{NATURE}/SM_Stupen"), steps, 200, True, True)

# bambusovy les: husty kolem mytiny a podel stezky, dal ridne; dalsi haje lemuji cestu k chramu a k hradu
trail = lambda x, y: min(along(x, y, a, b) for a, b in zip(ROADS[5][3:], ROADS[5][4:]))
thick = lambda x, y: smooth(36, 22, math.dist((x, y), GROVE)) + smooth(15, 7, trail(x, y))
bamboo = fill(430, (82, -186), 50, lambda x, y: open_ground(x, y, 2.9) and thick(x, y) > 0.25 + rnd.random() * 0.5 and clear(x, y, 1.9) and not (y > -150 and on_path(x, y) < 5), (0.8, 1.15), 12)
bamboo += fill(150, (-61, 232), 62, lambda x, y: 4.6 < on_path(x, y) < 13 and y < 287 and noise(x, y, 15, 40) > 0.36 and open_ground(x, y, 4.6) and no_pack(x, y) and clear(x, y, 2.2), (0.75, 1.1), 12)
bamboo += fill(40, (58, -74), 26, lambda x, y: 5.5 < on_path(x, y) < 13 and noise(x, y, 12, 41) > 0.42 and open_ground(x, y, 5.5) and no_pack(x, y) and clear(x, y, 2.4) and slope(x, y)[2] > 0.85, (0.7, 1.0), 12)
# pred oblicejem poustevnika nesmi stat kmen, jinak je pri rozhovoru zakryty
bamboo = [t for t in bamboo if math.dist((t.translation.x / 100, t.translation.y / 100), FOLK["Poustevnik"]) > 4]
scatter("Bambus", nature("bambus")[0], bamboo, 150, True, True)
wild = lambda x, y: math.dist((x, y), GROVE) > 38 and trail(x, y) > 12
# cervene javory tam, kde uz neni jaro: chram, udoli padlych, souteska, sever kraje
autumn = lambda x, y: y > 135 or min(math.dist((x, y), p) for p in (TEMPLE, GRAVES, GORGE)) < 100
sakura = fill(38, START, 62, lambda x, y: math.dist((x, y), START) > 13 and open_ground(x, y, 4.5) and clear(x, y, 6.5), (0.36, 0.5), 15, squash=1.7)
sakura += fill(150, (0, 0), 330, lambda x, y: 5 < on_path(x, y) < 24 and wild(x, y) and math.dist((x, y), SWAMP) > 62 and open_ground(x, y, 5) and no_pack(x, y) and clear(x, y, 9), (0.36, 0.55), 15, squash=1.6)
sakura += fill(16, CASTLE, 44, lambda x, y: math.dist((x, y), CASTLE) < 45 and math.dist((x, y), YARD) > 11 and open_ground(x, y, 5) and clear(x, y, 6.5), (0.36, 0.5), 15, squash=1.6)
maples = [t for t in sakura if autumn(t.translation.x / 100, t.translation.y / 100)]
sakura = [t for t in sakura if not autumn(t.translation.x / 100, t.translation.y / 100)]
for spot, count, near_by, far_off in ((TEMPLE, 26, 20, 52), (GRAVES, 26, 36, 62), (GORGE, 12, 40, 66), (GROVE, 4, 9, 13)):
    maples += fill(count, spot, far_off, lambda x, y: near_by < math.dist((x, y), spot) < far_off and open_ground(x, y, 4) and clear(x, y, 3 if spot == GROVE else 6) and slope(x, y)[2] > 0.8, (0.3, 0.38) if spot == GROVE else (0.36, 0.56), 15, squash=1.6)
scatter("Sakury", unreal.load_asset(f"{NATURE}/SM_Sakura"), sakura, 200, True, True, 1)
scatter("Javory", unreal.load_asset(f"{NATURE}/SM_Javor"), maples, 200, True, True, 1)
wood = lambda x, y: rnd.random() < smooth(0.42, 0.68, forest(x, y)) + 0.04 and slope(x, y)[2] > 0.72 and math.dist((x, y), START) > 46 and math.dist((x, y), CASTLE) > 47 and wild(x, y) and open_ground(x, y, 6) and no_pack(x, y) and clear(x, y, 3.2)
scatter("Stromy", unreal.load_asset(f"{NATURE}/SM_Tree"), fill(2800, (0, 0), HALF - 9, wood, (0.5, 0.9), 20, squash=1.45), 340, True, True, 1)
pines = fill(380, (0, 0), HALF - 21, lambda x, y: wood(x, y) and noise(x, y, 70, 10) > 0.5, (0.45, 0.75), 15)
scatter("Borovice", unreal.load_asset(f"{NATURE}/SM_Pine"), pines, 170, True, True, 1)
out("borovice stoji na", *(f"{t.translation.x / 100:.0f},{t.translation.y / 100:.0f}" for t in pines[:12]))

for k, m in enumerate(nature("rock_moss_set_01") + nature("rock_moss_set_02")[3:5]):
    scatter(f"Kameny{k}", m, fill(100, (0, 0), HALF - 11, lambda x, y: open_ground(x, y, 4.5) and wild(x, y) and no_pack(x, y), (0.4, 1.7), 14, True), 100, True, True)
steep = lambda x, y: 0.7 < slope(x, y)[2] < 0.86 and on_path(x, y) > 14 and along(x, y, TOP, BASE) > 30 and not built(x, y, 8) and clear(x, y, 4)
for k, (name, count, scale) in enumerate((("SM_RockNordic_01", 70, (0.6, 1.5)), ("SM_RockNordic_02", 80, (0.6, 1.6)), ("SM_RockNordic_03", 70, (0.8, 1.8)))):
    scatter(f"Skaly{k}", unreal.load_asset(f"{ROCKS}/{name}"), fill(count, (0, 0), HALF - 10, steep, scale, 130, True), 300, True, True)

# na schodech trava neroste: metrova policka kolem kazdeho stupne
treads = {(round(t.translation.x / 100) + i, round(t.translation.y / 100) + j) for t in steps for i in (-1, 0, 1) for j in (-1, 0, 1)}
meadow = lambda x, y: on_path(x, y) > 2.6 and (round(x), round(y)) not in treads and slope(x, y)[2] > 0.8 and math.dist((x, y), CAMP) > 45 and math.dist((x, y), START) > 9 and not built(x, y, -3.5) and not in_castle(x, y) and math.dist((x, y), LAVA) > 70 and math.dist((x, y), GORGE) > 40 and not wet(x, y)
# Vysoka kvalita z ni kresli 56 %, Ultra vsechnu, viz DefaultScalability.ini
grass = fill(150000, (0, 0), HALF - 28, lambda x, y: meadow(x, y) and noise(x, y, 22, 11) > 0.2, (1.4, 2.9), 2, True)
scatter("Trava", unreal.load_asset(f"{NATURE}/SM_Trava"), grass, 48, False, False)
for name, count, scale, test in (("Ferns/SM_Fern_01", 5800, (0.6, 1.2), lambda x, y: forest(x, y) > 0.5), ("Ferns/SM_Fern_03", 5800, (0.6, 1.2), lambda x, y: forest(x, y) > 0.5),
                                 ("Flowers/Buttercup/SM_Buttercup_Patch_01", 3400, (0.8, 1.2), lambda x, y: forest(x, y) < 0.45 and noise(x, y, 17, 14) > 0.55), ("Flowers/Heather/SM_Heather_Mesh_Clumps2", 3400, (0.8, 1.4), lambda x, y: noise(x, y, 25, 15) > 0.62)):
    scatter(name.split("/")[-1], unreal.load_asset(f"{KITE}/{name}"), fill(count, (0, 0), HALF - 28, lambda x, y: meadow(x, y) and test(x, y), scale, 3, True), 60, False, False)

# vesnice a osada: hustsi trava az k domum, kvetiny u plotu, keriky a oblazky u jezirka
FOLK_KENTA = (-9.3, -195.6)
garden = lambda spot, r: lambda x, y: math.dist((x, y), spot) < r and meadow(x, y) and all(abs(x - p[1]) > 1.6 or abs(y - p[2]) > 1.6 for p in PROPS)
beds = [(px + rnd.uniform(-0.9, 0.9), py + rnd.uniform(-0.9, 0.9)) for px, py in fences for _ in range(3)] + [(path_x(y) + s * rnd.uniform(4.4, 6.6), y) for y in (-181 + 0.5 * k for k in range(34)) for s in (-1, 1)]
beds = [item(x, y, rnd.uniform(0.75, 1.25), 3, True) for x, y in beds if on_path(x, y) > 2.6 and not wet(x, y)]
lush = fill(9500, START, 62, garden(START, 62), (0.9, 1.7), 2, True) + fill(2600, HAMLET, 40, garden(HAMLET, 40), (0.9, 1.7), 2, True)
scatter("Trava_vesnice", unreal.load_asset(f"{NATURE}/SM_Trava"), lush, 48, False, False)
for k, (name, count) in enumerate((("Yarrow/SM_Yarrow", 260), ("FieldScabious/SM_FieldScabious_01", 260), ("Buttercup/SM_Buttercup_Patch_01", 240))):
    more = fill(count, START, 55, lambda x, y: garden(START, 55)(x, y) and noise(x, y, 9, 31 + k) > 0.6, (0.8, 1.3), 3, True)
    scatter("Zahony_" + name.split("/")[0], unreal.load_asset(f"{KITE}/Flowers/{name}"), beds[k::3] + more, 60, False, False)
for k, m in enumerate(nature("shrub_02")):
    items = []
    for spot, r, count in ((START, 58, 34), (YARD, 30, 12), (TEMPLE, 34, 14)):
        items += fill(count, spot, r, lambda x, y: garden(spot, r)(x, y) and open_ground(x, y, 5 if spot == START else 3.5) and (spot == START or math.dist((x, y), spot) > 14), (0.8, 1.4), 4, True)
    scatter(f"Kere{k}", m, items, 80, True, False)
river = unreal.load_asset("/Game/KiteDemo/Environments/Rocks/River_Rock_01/SM_River_Rock_01")
size = river.get_bounding_box()
size = max(size.max.x - size.min.x, size.max.y - size.min.y) / 100
scatter("Oblazky", river, [item(POND[0] + r * math.cos(a), POND[1] + r * math.sin(a), rnd.uniform(0.18, 0.5) / size, 4, True) for r, a in ((rnd.uniform(5.0, 7.4), rnd.uniform(0, 6.283)) for _ in range(150))], 45, False, False)

# rakosi v melcine a lekniny na hladine; leknin lezi 1 cm nad vodou
reeds = fill(34, POND, 8.5, lambda x, y: -0.55 < ground(x, y) < -0.16 and math.dist((x, y), FOLK_KENTA) > 3.5, (0.55, 0.85), 4)
reeds += fill(150, LAKE, 40, lambda x, y: -0.75 < ground(x, y) < -0.12 and abs(math.atan2(math.sin(math.atan2(y - LAKE[1], x - LAKE[0]) - math.atan2(HAMLET[1] - LAKE[1], HAMLET[0] - LAKE[0])), 1)) > 0.13 and noise(x, y, 11, 42) > 0.4, (0.8, 1.3), 6)
reeds += fill(330, SWAMP, 62, lambda x, y: -0.7 < ground(x, y) < -0.14 and on_path(x, y) > 4 and noise(x, y, 9, 43) > 0.38, (0.8, 1.35), 6)
scatter("Rakosi", nature("rakosi")[0], reeds, 75, True, False)
pads = []
for spot, count, limit, deep in ((POND, 5, 5, -0.8), (LAKE, 46, 30, -1.0), (SWAMP, 110, 60, -0.47)):
    for t in fill(count, spot, limit, lambda x, y: ground(x, y) < deep and clear(x, y, 2.6 if spot != POND else 2.0) and (spot != LAKE or noise(x, y, 13, 44) > 0.45), (0.8, 1.25)):
        t.translation = unreal.Vector(t.translation.x, t.translation.y, -29.0)
        pads.append(t)
scatter("Lekniny", nature("lekniny")[0], pads, 80, False, False)
# kere a parezy v lesich u cest, at stromy nestoji na holem travniku
for k, m in enumerate(nature("shrub_02") + nature("shrub_01")):
    scatter(f"Podrost{k}", m, fill(70, (0, 0), HALF - 60, lambda x, y: 5 < on_path(x, y) < 45 and forest(x, y) > 0.42 and open_ground(x, y, 5) and wild(x, y) and no_pack(x, y), (0.8, 1.6), 4, True), 75, True, False)
for k, m in enumerate(nature("tree_stump_01")):
    scatter(f"Parezy{k}", m, fill(16, (0, 0), HALF - 60, lambda x, y: 5 < on_path(x, y) < 40 and forest(x, y) > 0.5 and open_ground(x, y, 5) and wild(x, y) and no_pack(x, y), (0.7, 1.3), 5, True), 90, True, True)
for name, count, scale in (("Ferns/SM_Fern_01", 260, (0.7, 1.2)), ("Ferns/SM_Fern_03", 260, (0.6, 1.1))):
    scatter("Haj_" + name[-7:], unreal.load_asset(f"{KITE}/{name}"), fill(count, (82, -186), 48, lambda x, y: on_path(x, y) > 2.4 and math.dist((x, y), GROVE) > 9 and thick(x, y) > 0.2, scale, 3, True), 55, False, False)
# mlha nizko nad zemi: (stred, polomer v metrech, hustota); engine kulovou a vyskovou slozku nasobi, proto nesmi byt zadna nulova. Vrstva je vysoka 2.5 m.
for spot, r, dense in ((SWAMP, 78, 1.0), (GRAVES, 52, 0.8), (LAKE, 46, 0.7), (GROVE, 44, 0.35)):
    a = spawn(unreal.LocalFogVolume, *spot, ground(*spot) * 100 - 60, 0, "Mlha", r / 5.0)
    c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
    for k, v in dict(radial_fog_extinction=1.0, height_fog_extinction=0.001 * r * dense, height_fog_falloff=40.0 * r, height_fog_offset=0.0, fog_phase_g=0.35, fog_albedo=unreal.LinearColor(0.86, 0.92, 1.0, 1)).items():
        c.set_editor_property(k, v)

# --- osada, bazina, udoli padlych, souteska, spalena zem a chram -------------------------
OBJ = unreal.load_asset(f"{NATURE}/M_Object")
WOODEN = unreal.load_asset(f"{VILLAGERS}/MI_hul")
near = lambda spot, angle, r: (spot[0] + r * math.cos(angle), spot[1] + r * math.sin(angle))
aim = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def reach(a, metres):
    """Drobnosti se z dalky nekresli"""
    a.static_mesh_component.set_editor_property("ld_max_draw_distance", metres * 100.0)
    return a


def plank(x, y, z, yaw, size, pitch=0.0, roll=0.0, folder="Osada"):
    """Tram nebo prkno; z v metrech je stred, size v metrech"""
    a = place(cube, x, y, 0, 1.0, folder)
    a.set_actor_location_and_rotation(unreal.Vector(x * 100, y * 100, z * 100), unreal.Rotator(roll, pitch, yaw), False, False)
    a.set_actor_scale3d(unreal.Vector(*size))
    a.static_mesh_component.set_material(0, WOODEN)
    return reach(a, 90)


# rybarska osada
for x, y in COTTAGES:
    face("dum", x, y, HAMLET, folder="Osada")
face("hostinec", *TAVERN, HAMLET, folder="Osada")
for k in range(5):
    x, y = near(HAMLET, 1.13 + k * 1.257, 9.5)
    reach(face("lampion" if k % 2 else "lucerna", x, y, HAMLET, folder="Osada"), 120)
lamp(*HAMLET, 300, 220.0, 1500.0)
sheet(*LAKE, 64, WATER)
PIER = math.atan2(HAMLET[1] - LAKE[1], HAMLET[0] - LAKE[0])
# molo: prkna od brehu 11 m do jezera, zidka kolem vody ho obchazi
fence("SM_ShoreLake", LAKE, 120, 31, lambda a: 11.0 if abs((a - PIER + math.pi) % (2 * math.pi) - math.pi) < 0.085 else 0.0)
edge_r = next(r / 10 for r in range(150, 400) if ground(*near(LAKE, PIER, r / 10)) > -0.28)
for k in range(28):
    x, y = near(LAKE, PIER, edge_r + 2.0 - 0.5 * k)
    plank(x, y, 0.06 + rnd.uniform(-0.01, 0.01), math.degrees(PIER) + rnd.uniform(-1, 1), (0.47, 2.7, 0.07))
for r in (0.5, -5.0, -11.0):
    for side in (-1.3, 1.3):
        x, y = near(LAKE, PIER, edge_r + r)
        plank(x - side * math.sin(PIER), y + side * math.cos(PIER), -0.35, 0, (0.16, 0.16, 2.0))
lamp(*near(LAKE, PIER, edge_r - 11.6), 170, 22.0, 700.0)
for dx, dy, z, yaw in ((-7.0, 2.6, -46, 8), (-2.5, -10.5, None, 74)):
    x, y = beside(near(LAKE, PIER, edge_r), near(LAKE, PIER, edge_r + 10), dx, dy)
    a = place(JP["lodka"], x, y, math.degrees(PIER) + yaw, 1.0, "Osada", 4)
    if z is not None:
        a.set_actor_location(unreal.Vector(x * 100, y * 100, z), False, False)
    reach(a, 130)

# bazina: hladina ve vsech kaluzich a rozbity kupcuv vuz
sheet(*SWAMP, 118, WATER)
x, y = FOLK["Vuz"]
z = ground(x, y)
plank(x, y, z + 0.55, 25, (2.6, 1.3, 0.08), 0, 17, "Bazina")
for side in (-0.65, 0.65):
    plank(x - side * math.sin(math.radians(25)), y + side * math.cos(math.radians(25)), z + 0.72 - side * 0.3, 25, (2.6, 0.06, 0.34), 0, 17, "Bazina")
for dx, dy, s, yaw in ((2.1, 0.6, 0.62, 12), (2.6, -0.7, 0.5, 50), (-1.9, 1.5, 0.56, 70), (0.5, -1.9, 0.6, 33)):
    plank(x + dx, y + dy, ground(x + dx, y + dy) + s * 0.36, yaw, (s, s, s), rnd.uniform(-14, 14), rnd.uniform(-14, 14), "Bazina")
wheel = Shape(5)
ring = [(62 * math.cos(k * math.pi / 10), 0, 62 * math.sin(k * math.pi / 10), 5, 5) for k in range(21)]
wheel.tube(ring, BARK, 6)
for k in range(4):
    a = k * math.pi / 4
    wheel.tube([(-60 * math.cos(a), 0, -60 * math.sin(a), 3, 3), (60 * math.cos(a), 0, 60 * math.sin(a), 3, 3)], BARK, 5)
SM["Kolo"] = mesh_asset(wheel, f"{W}/SM_Kolo", low, None)
for dx, dy, dz, roll, yaw in ((-0.4, -0.95, 0.5, 14, 25), (1.5, 2.2, 0.06, 88, 0)):
    a = place(SM["Kolo"], x + dx, y + dy, 0, 1.0, "Bazina")
    a.set_actor_location_and_rotation(unreal.Vector((x + dx) * 100, (y + dy) * 100, (ground(x + dx, y + dy) + dz) * 100), unreal.Rotator(roll, 0, yaw), False, False)
    reach(a, 90)
x, y = FOLK["Bubenik"]
place(SM["Campfire"], x + 1.5, y - 2.6, 0, 0.8, "Bazina")
flame(x + 1.5, y - 2.6, ground(x + 1.5, y - 2.6) * 100 + 5, 1.3)
lamp(x + 1.5, y - 2.6, ground(x, y) * 100 + 130, 260.0, 1100.0, (255, 130, 50))

# udoli padlych: mece zabodnute v zemi, lucerny a studene svetlo
SWORDS = [unreal.load_asset(f"/Game/Metin/Weapons/{n}") for n in ("SM_Mec_Hruby", "SM_Mec_Rytirsky", "SM_Sword_Moon")]
field = [(x, y) for x, y in ((GRAVES[0] + rnd.uniform(-34, 34), GRAVES[1] + rnd.uniform(-30, 30)) for _ in range(400)) if math.dist((x, y), GRAVES) < 34 and on_path(x, y) > 3 and all(math.dist((x, y), s[:2]) > 5 for s in stones)]
graves = []
for p in field:
    if len(graves) < 66 and all(math.dist(p, q) > 3.2 for q in graves):
        graves.append(p)
for n, mesh in enumerate(SWORDS):
    b, items = mesh.get_bounding_box(), []
    # cepel je nejdelsi osa a miri od rukojeti; otocit tak, aby mirila do zeme
    span = sorted((max(abs(getattr(b.min, k)), abs(getattr(b.max, k))), k, abs(getattr(b.max, k)) >= abs(getattr(b.min, k))) for k in "xyz")[-1]
    roll, pitch = {("x", True): (0, -90), ("x", False): (0, 90), ("y", True): (90, 0), ("y", False): (-90, 0), ("z", True): (180, 0), ("z", False): (0, 0)}[span[1:]]
    for x, y in graves[n::len(SWORDS)]:
        items.append(unreal.Transform(location=[x * 100, y * 100, ground(x, y) * 100 + span[0] * rnd.uniform(0.6, 0.72)], rotation=unreal.Rotator(roll + rnd.uniform(-11, 11), pitch + rnd.uniform(-11, 11), rnd.uniform(0, 360)), scale=[1.0] * 3))
    scatter(f"Mece{n}", mesh, items, 75, False, False)
for k in range(7):
    x, y = near(GRAVES, 0.45 + k * 0.9, 31)
    if on_path(x, y) > 3:
        reach(face("lucerna", x, y, GRAVES, folder="Udoli padlych"), 120)
        lamp(x, y, ground(x, y) * 100 + 130, 130.0, 900.0, (90, 160, 255))
for side in (-3.6, 3.6):
    statue(-250, 66.5 + side * 1.4, 90)

# kamenna souteska: brana na konci cesty a balvany pod stenami
for k in range(24):
    x, y = near(GORGE, k * 0.262 + rnd.uniform(-0.08, 0.08), rnd.uniform(27, 30.5))
    if on_path(x, y) > 5:
        reach(place(STONES[k % len(STONES)], x, y, k * 83, rnd.uniform(1.0, 2.4), "Souteska", 16), 150)
for side in (-7, 7):
    ruin("JunglePillarBlockPiece_CombinedA", 246, 97.6 + side, 40 * side, 1.3, -90)
for k in range(5):
    x, y = near(GORGE, 0.6 + k * 1.1, 24)
    ruin(f"JunglePillarBlockPiece_Combined{'ABC'[k % 3]}", x, y, k * 63, 0.9, -40)


def boulder(name, x, y, metres, folder, sink):
    m = unreal.load_asset(name)
    b = m.get_bounding_box()
    s = metres * 100 / max(b.max.x - b.min.x, b.max.y - b.min.y)
    reach(place(m, x, y, rnd.uniform(0, 360), s, folder, sink * metres * 100 + b.min.z * s), 190)


for k in range(18):
    x, y = near(GORGE, k * 0.7 + rnd.uniform(-0.2, 0.2), rnd.uniform(16, 31))
    if on_path(x, y) > 5 and no_pack(x, y) and all(math.dist((x, y), s[:2]) > 9 for s in stones):
        boulder("/Game/KiteDemo/Environments/Rocks/Medium_Boulder_001/Medium_Boulder_001", x, y, rnd.uniform(1.6, 4.2), "Souteska", 0.12)

# spalena zem: jezirka lavy, plameny a zuhelnatele parezy
for k in range(34):
    x, y = near(LAVA, k * 2.4, 12 + 1.75 * k)
    if on_path(x, y) > 4 and not built(x, y, 1) and no_pack(x, y) and all(math.dist((x, y), s[:2]) > 9 for s in stones) and math.dist((x, y), FOLK["Vyhnanec"]) > 6:
        boulder(f"{ROCKS}/SM_RockNordic_{4 + k % 4:02d}", x, y, rnd.uniform(2.2, 6.5), "Spalena zem", 0.14)
lava = fresh("M_Lava", W, unreal.Material, unreal.MaterialFactoryNew())[0]
MEL.delete_all_material_expressions(lava)
lava.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
MEL.connect_material_property(custom(lava, """struct N { float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5); }
 float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); } } q;
float t = View.GameTime * 0.11; float2 p = P.xy * 0.006;
p += float2(q.n(p * 0.8 + t), q.n(p * 0.8 - t + 7)) * 1.3;
float a = 1 - abs(q.n(p * 1.4 + float2(t, 0)) * 2 - 1), b = 1 - abs(q.n(p * 3.1 - float2(0, t)) * 2 - 1);
float c = saturate(a * 0.75 + b * 0.35);
return lerp(float3(0.05, 0.008, 0.003), float3(3.2, 0.62, 0.05), smoothstep(0.42, 0.9, c)) + float3(4.0, 1.9, 0.35) * pow(c, 9);""", F3, {"P": (node(lava, unreal.MaterialExpressionWorldPosition, -900, 0), "")}), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(lava)
EAL.save_loaded_asset(lava, False)
for k, (dx, dy, r) in enumerate(POOLS):
    spot = (LAVA[0] + dx, LAVA[1] + dy)
    sheet(*spot, 2 * r + 3, lava, "Spalena zem")
    fence(f"SM_Lava{k}", spot, 20, int(r) + 6)
    lamp(*spot, 160, 900.0, 1700.0, (255, 90, 25))
    for j in range(3):
        x, y = near(spot, 0.7 + k + j * 2.1, r + 1.9)
        flame(x, y, ground(x, y) * 100 - 5, rnd.uniform(0.8, 1.5))
for n in range(4):
    # okraj z drobnych skal zakryje ostrou hranu terenu
    rim = [item(*near((LAVA[0] + dx, LAVA[1] + dy), (n + 4 * j) * 0.27 + rnd.uniform(-0.08, 0.08), r + rnd.uniform(0.3, 1.1)), rnd.uniform(1.2, 2.5), 22) for dx, dy, r in POOLS for j in range(6)]
    scatter(f"LavaOkraj{n}", unreal.load_asset(f"{ROCKS}/SM_RockNordic_{n + 4:02d}"), rim, 150, True, True)
STUMPS = nature("tree_stump_01")
for k in range(16):
    x, y = near(LAVA, k * 2.4, 14 + 2.6 * k)
    if on_path(x, y) > 3 and not built(x, y, 1):
        reach(place(STUMPS[k % len(STUMPS)], x, y, k * 77, rnd.uniform(0.9, 1.6), "Spalena zem", 4), 130)

# chram a cesta pod tisicem bran
face("svatyne", *TEMPLE, (TEMPLE[0], 0), 1.25, "Chram")
for r in ROADS[-1:]:
    for a, b in zip(r[1:], r[2:]):
        n = int(math.dist(a, b) / 4.2)
        for k in range(n):
            x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            reach(face("torii", x, y, (x + b[0] - a[0], y + b[1] - a[1]), 1.05, "Chram"), 110)
for side in (-6.5, 6.5):
    for dy in (-9, -15):
        x, y = TEMPLE[0] + side, TEMPLE[1] + dy
        reach(face("lucerna", x, y, (TEMPLE[0], y), folder="Chram"), 120)
        lamp(x, y, ground(x, y) * 100 + 130, 90.0, 700.0)

# --- postavy s ukoly, jejich pribeh je v make_quests.py ------------------------------------
extra = lambda name, slot: unreal.SmithPart(unreal.load_asset(f"{VILLAGERS}/{name}"), [slot])
KASA, STAFF, ROD = extra("SK_Kasa", "Klobouk"), extra("SK_Hul", "Drevo"), extra("SK_Prut", "Drevo")
NARBASH = "/Game/ParagonNarbash/Characters/Heroes/Narbash"
GRUX_HOME = "/Game/ParagonGrux/Characters/Heroes/Grux"


def person(who, title, x, y, target, greeting, robe=None, parts=(), mesh=None, suit=None, idle=f"{GREY}/Animations/Idle", scale=1.0, floor=None, **more):
    a = spawn(unreal.Smith, x, y, (ground(x, y) * 100 if floor is None else floor) + 90 * scale, aim((x, y), target), "Postavy", scale)
    a.set_actor_label(who)
    body = a.get_editor_property("mesh")
    body.set_skeletal_mesh_asset(unreal.load_asset(mesh or f"{VILLAGERS}/SK_Roucho"))
    if robe:
        body.set_material(0, unreal.load_asset(f"{VILLAGERS}/MI_roucho_{robe}"))
        more["parts"], more["shape"] = [head(who), *parts], unreal.FaceShape(build=1)
        if KASA in parts:
            more["portrait_distance"] = 205
    if suit:        # brneni hrdiny bez jeho hlavy, tu ma kazdy svoji
        body.set_skeletal_mesh_asset(unreal.load_asset(f"{VILLAGERS}/SK_Hlava_{who}"))
        more["parts"], more["shape"] = [unreal.SmithPart(unreal.load_asset(suit[0]), suit[1].split())], unreal.FaceShape(build=0.7)
    for k, v in dict(id=who, title=title, greeting=greeting, idle=unreal.load_asset(idle), **more).items():
        a.set_editor_property(k, v)


person("Starosta", "Stařešina Hiroši", 6.5, -205.5, START, "Dokud hoří lucerny, vesnice žije. Děkuji, že jsi tu s námi.", "starosta", (STAFF,))
person("Lovec", "Lovec Kenta", -9.3, -195.6, START, "Ticho. Les poslouchá.", "lovec", (KASA,))
person("Mnich", "Mnich Dógen", *FOLK["Mnich"], WEST, "Vítr obrací stránky i tam, kde nikdo nečte.", "mnich")
person("Rybar", "Rybář Sabu", *near(LAKE, PIER, edge_r - 9.4), LAKE, "Pst. Berou.", "rybar", (KASA, ROD), floor=10)
person("Kupec", "Kupec Hanzó", *FOLK["Kupec"], HAMLET, "Pro tebe zvláštní cena. Vyšší, ale zvláštní.", "kupec", forge=True)
person("Bubenik", "Bubeník Goro", *FOLK["Bubenik"], (200, -193), "Bum bum! Goro má dnes dobrý rytmus.", mesh=f"{NARBASH}/Skins/TribalVibe/Meshes/Narbash_TribalVibe", idle=f"{NARBASH}/Animations/Idle_relaxed", portrait_distance=215)
person("General", "Generál Katsuro", YARD[0] + 3.5, YARD[1] - 3.5, TOP, "Hrad stojí. Zatím.", suit=("/Game/Metin/Armor/SK_Zbroj_Stribro", "M00 M01 M02 M03 M05 M07 M09"), portrait_distance=155)
person("Duch", "Duch samuraje Kenšin", *FOLK["Duch"], (-225, 62), "Vítr mi prochází hrudí a já ho stejně necítím.", suit=(f"{GREY}/Skins/Novaborn/Meshes/Greystone_Novaborn", "m01 m02 m03 m04 m05 m06 m13 m14 m15"), glow=unreal.load_asset(f"{VILLAGERS}/M_Duch"))
person("Vyhnanec", "Vyhnanec Urgak", *FOLK["Vyhnanec"], (200, 205), "Skřet bez kmene. Člověk bez strachu. Zvláštní dvojice.", mesh=f"{GRUX_HOME}/Skins/Tier_1_5/Chestplate/Meshes/GruxChestplate", idle=f"{GRUX_HOME}/Animations/Idle", portrait_distance=235)
person("Poustevnik", "Poustevník Rjú", *FOLK["Poustevnik"], (-62, 262), "Kdo spěchá, projde jen bránou. Kdo ne, projde i sebou.", "poustevnik", (KASA, STAFF))
lamp(FOLK["Duch"][0] - 1.6, FOLK["Duch"][1] + 1.6, ground(*FOLK["Duch"]) * 100 + 160, 40.0, 800.0, (90, 170, 255))

out("level saved", unreal.EditorLoadingAndSavingUtils.save_map(world, MAP), unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True))
out("done, actors", len(eas.get_all_level_actors()))