import bpy, os, sys, math
import numpy as np

# ---------------------------------------------------------
# Argumentos opcionais via: blender --background --python gen_map.py -- --seed 42 --name mapa
# ---------------------------------------------------------
SEED = 42
MAP_NAME = "mapa"
if "--" in sys.argv:
    args = sys.argv[sys.argv.index("--") + 1:]
    i = 0
    while i < len(args):
        if args[i] == "--seed" and i + 1 < len(args):
            SEED = int(args[i + 1]); i += 2
        elif args[i] == "--name" and i + 1 < len(args):
            MAP_NAME = args[i + 1]; i += 2
        else:
            i += 1

rng = np.random.default_rng(SEED)

MAP_SIZE = 220.0
HALF = MAP_SIZE * 0.5
TERRAIN_RES = 140
WATER_RES = 110
WATER_LEVEL = 0.0

TEX_DIR = os.path.abspath("assets/textures_map")
OUT_DIR = os.path.abspath("assets/models")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------------------------------------------
# Ruido procedural rapido em NumPy (sem libs externas)
# ---------------------------------------------------------
def value_noise_2d(X, Y, freq, seed_offset):
    nrng = np.random.default_rng(SEED + seed_offset)
    gs = max(4, int(freq) + 4)
    grid = nrng.random((gs, gs), dtype=np.float32)

    u = (X + HALF) / MAP_SIZE * freq
    v = (Y + HALF) / MAP_SIZE * freq
    ix = np.floor(u).astype(np.int32)
    iy = np.floor(v).astype(np.int32)
    fx = u - ix
    fy = v - iy
    sx = fx * fx * (3.0 - 2.0 * fx)
    sy = fy * fy * (3.0 - 2.0 * fy)

    ix0 = np.clip(ix, 0, gs - 2)
    iy0 = np.clip(iy, 0, gs - 2)

    n00 = grid[iy0, ix0]
    n10 = grid[iy0, ix0 + 1]
    n01 = grid[iy0 + 1, ix0]
    n11 = grid[iy0 + 1, ix0 + 1]

    nx0 = n00 + (n10 - n00) * sx
    nx1 = n01 + (n11 - n01) * sx
    return nx0 + (nx1 - nx0) * sy

def fbm_2d(X, Y, octaves=4, base_freq=3.0, seed_offset=100):
    val = np.zeros_like(X, dtype=np.float32)
    amp = 0.5
    freq = base_freq
    norm = 0.0
    for o in range(octaves):
        val += amp * value_noise_2d(X, Y, freq, seed_offset + o * 37)
        norm += amp
        amp *= 0.5
        freq *= 2.05
    return val / norm

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

# ---------------------------------------------------------
# Definicao geografica: Rio, Lago, Morros, Vila e Estrada
# ---------------------------------------------------------
LAKE_CX = float(14.0 + rng.uniform(-5.0, 5.0))
LAKE_CY = float(-4.0 + rng.uniform(-4.0, 4.0))
LAKE_RX = float(rng.uniform(22.0, 27.0))
LAKE_RY = float(rng.uniform(17.0, 22.0))

RIVER_PHASE = float(rng.uniform(-0.35, 0.35))
def river_center_y(x):
    return -10.0 + 16.0 * np.sin(x * 0.030 + RIVER_PHASE) + 5.5 * np.cos(x * 0.068)

# Morros internos aleatorios ao redor do vale
HILLS = [
    (float(rng.uniform(-78, -50)), float(rng.uniform(35, 72)),  float(rng.uniform(26, 36)), float(rng.uniform(14, 22))),
    (float(rng.uniform(48, 80)),   float(rng.uniform(38, 72)),  float(rng.uniform(28, 38)), float(rng.uniform(15, 24))),
    (float(rng.uniform(-72, -38)), float(rng.uniform(-78, -48)),float(rng.uniform(25, 34)), float(rng.uniform(12, 19))),
    (float(rng.uniform(42, 78)),   float(rng.uniform(-76, -44)),float(rng.uniform(24, 34)), float(rng.uniform(11, 18))),
    (float(rng.uniform(-8, 18)),   float(rng.uniform(62, 82)),  float(rng.uniform(24, 32)), float(rng.uniform(10, 16))),
]

def base_terrain_height(x, y):
    X = np.asarray(x, dtype=np.float32)
    Y = np.asarray(y, dtype=np.float32)

    # Relevo base suave com ondulações
    n = fbm_2d(X, Y, octaves=4, base_freq=2.6, seed_offset=10)
    h = 2.6 + (n - 0.35) * 9.5

    # Morros internos
    for hx, hy, hr, hh in HILLS:
        d2 = (X - hx) ** 2 + (Y - hy) ** 2
        h = h + hh * np.exp(-d2 / (2.0 * (hr * 0.52) ** 2))

    # Cadeia de montanhas na borda do mapa (contencao natural)
    edge = np.maximum(np.abs(X), np.abs(Y))
    ring = smoothstep(HALF - 34.0, HALF - 2.0, edge)
    ridge_n = fbm_2d(X, Y, octaves=3, base_freq=5.2, seed_offset=510)
    h = h + ring * (14.0 + 20.0 * ridge_n)

    # Area um pouco mais plana para a vila (margem norte do lago)
    vill_d = np.sqrt(((X - 2.0) / 42.0) ** 2 + ((Y - 34.0) / 22.0) ** 2)
    vill_flat = 1.0 - smoothstep(0.55, 1.35, vill_d)
    h = h * (1.0 - 0.55 * vill_flat) + 4.4 * (0.55 * vill_flat)

    # Lago organico
    warp = (fbm_2d(X, Y, octaves=2, base_freq=6.0, seed_offset=900) - 0.5) * 0.34
    lake_d = np.sqrt(((X - LAKE_CX) / LAKE_RX) ** 2 + ((Y - LAKE_CY) / LAKE_RY) ** 2) + warp
    lake_mask = 1.0 - smoothstep(0.45, 1.30, lake_d)
    lake_floor = -4.6 + 1.2 * smoothstep(0.0, 0.9, lake_d)
    h = h * (1.0 - lake_mask) + lake_floor * lake_mask

    # Rio sinuoso atravessando o mapa e alimentando o lago
    ry = river_center_y(X)
    r_warp = (fbm_2d(X, Y, octaves=2, base_freq=7.5, seed_offset=777) - 0.5) * 4.5
    r_dist = np.abs(Y - ry) + r_warp
    r_width = 7.5 + 2.5 * np.sin(X * 0.055 + 1.2)
    r_mask = 1.0 - smoothstep(r_width * 0.55, r_width * 1.95, r_dist)
    # Nas bordas do rio dentro do lago, preserva a profundidade maior do lago
    r_target = np.minimum(h, -2.8)
    h = h * (1.0 - r_mask) + r_target * r_mask

    return h

# Escolha das posicoes das casas na vila (6 casas + variedade)
HOUSE_TEMPLATES = [
    # (nome_parede, nome_telhado, w, d, wall_h, roof_h, has_porch, has_chimney)
    ("Wall_Cream", "Roof_Terracotta", 7.6, 6.2, 3.6, 2.3, True,  True),
    ("Wall_Beige", "Roof_Slate",      8.4, 6.6, 3.9, 2.5, True,  True),
    ("Wood",       "Roof_Brown",      6.4, 5.4, 3.2, 2.1, True,  True),
    ("Wall_Sage",  "Roof_Slate",      7.2, 5.8, 3.5, 2.2, False, True),
    ("Wall_Cream", "Roof_Brown",      9.0, 6.8, 4.0, 2.6, True,  True),
    ("Wood",       "Roof_Terracotta", 6.0, 5.2, 3.1, 2.0, True,  False),
]

PLANNED_SPOTS = [
    (-24.0, 32.0), (-8.0, 37.0), (10.0, 34.0),
    (27.0, 31.0), (-16.0, 49.0), (16.0, 49.0),
]

HOUSE_SITES = []
for idx, (bx, by) in enumerate(PLANNED_SPOTS):
    hx = bx + float(rng.uniform(-2.8, 2.8))
    hy = by + float(rng.uniform(-2.2, 2.2))
    # Evita cair na agua
    hz = float(base_terrain_height(hx, hy))
    if hz < WATER_LEVEL + 2.4:
        hy += 10.0
        hz = float(base_terrain_height(hx, hy))
    hz = max(hz, WATER_LEVEL + 2.8)
    # Frente (-Y local) voltada para o lago/praca
    dx = LAKE_CX - hx
    dy = (LAKE_CY + 14.0) - hy
    rot_z = math.atan2(dx, -dy) + float(rng.uniform(-0.22, 0.22))
    HOUSE_SITES.append((hx, hy, hz, rot_z, HOUSE_TEMPLATES[idx % len(HOUSE_TEMPLATES)]))

# Altura final com platôs nivelados sob cada casa
def terrain_height(x, y):
    h = base_terrain_height(x, y)
    X = np.asarray(x, dtype=np.float32)
    Y = np.asarray(y, dtype=np.float32)
    for hx, hy, hz, _, tpl in HOUSE_SITES:
        rad = max(tpl[2], tpl[3]) * 0.72 + 2.4
        d = np.sqrt((X - hx) ** 2 + (Y - hy) ** 2)
        m = 1.0 - smoothstep(rad, rad + 6.5, d)
        h = h * (1.0 - m) + hz * m
    return h

# Calcula posicao do pier no lago e da ponte sobre o rio
BRIDGE_X = -34.0
br_cy = float(river_center_y(BRIDGE_X))
br_s = br_cy
while br_s > br_cy - 30.0 and float(terrain_height(BRIDGE_X, br_s)) < WATER_LEVEL + 0.85:
    br_s -= 0.5
br_n = br_cy
while br_n < br_cy + 30.0 and float(terrain_height(BRIDGE_X, br_n)) < WATER_LEVEL + 0.85:
    br_n += 0.5
BRIDGE_YS = (br_s - 1.5, br_n + 1.5)
BRIDGE_ZS = (float(terrain_height(BRIDGE_X, BRIDGE_YS[0])), float(terrain_height(BRIDGE_X, BRIDGE_YS[1])))

DOCK_X = LAKE_CX - 2.0
dock_start_y = LAKE_CY + LAKE_RY
while dock_start_y > LAKE_CY and float(terrain_height(DOCK_X, dock_start_y)) > WATER_LEVEL + 0.65:
    dock_start_y -= 0.4
dock_start_y += 1.2
dock_end_y = dock_start_y - 12.5

# Estrada de terra (polilinha ligando vila -> ponte e vila -> pier)
PATH_SEGMENTS = [
    [(BRIDGE_X, BRIDGE_YS[1]), (-24.0, 26.0)],
    [(-24.0, 26.0), (-8.0, 28.0)],
    [(-8.0, 28.0), (DOCK_X, 27.0)],
    [(DOCK_X, 27.0), (DOCK_X, dock_start_y)],
    [(DOCK_X, 27.0), (27.0, 25.0)],
    [(-8.0, 28.0), (-14.0, 42.0)],
    [(DOCK_X, 27.0), (14.0, 43.0)],
    [(BRIDGE_X, BRIDGE_YS[0]), (BRIDGE_X - 4.0, BRIDGE_YS[0] - 26.0)],
]

def dist_to_paths(X, Y):
    min_d = np.full_like(X, 9999.0, dtype=np.float32)
    for (ax, ay), (bx, by) in PATH_SEGMENTS:
        abx, aby = bx - ax, by - ay
        l2 = abx * abx + aby * aby + 1e-6
        t = np.clip(((X - ax) * abx + (Y - ay) * aby) / l2, 0.0, 1.0)
        px = ax + t * abx
        py = ay + t * aby
        d = np.sqrt((X - px) ** 2 + (Y - py) ** 2)
        min_d = np.minimum(min_d, d)
    return min_d

# ---------------------------------------------------------
# Geracao de texturas procedurais PNG (packed + salvas)
# ---------------------------------------------------------
def save_image(name, rgb_float, colorspace="sRGB"):
    arr = np.clip(rgb_float, 0.0, 1.0).astype(np.float32)
    h, w, _ = arr.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = arr
    path = os.path.join(TEX_DIR, f"{name}.png")
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.colorspace_settings.name = colorspace
    img.pack()
    return img

# 1. Textura completa do terreno (1024x1024) usando altura + inclinacao + estrada
bpy.ops.wm.read_factory_settings(use_empty=True)
print("Gerando texturas procedurais...")
TS = 1024
tx = np.linspace(-HALF, HALF, TS, dtype=np.float32)
ty = np.linspace(-HALF, HALF, TS, dtype=np.float32)
TY, TX = np.meshgrid(ty, tx, indexing="ij")
TH = terrain_height(TX, TY)

step_m = MAP_SIZE / (TS - 1)
gy, gx = np.gradient(TH, step_m)
slope = np.sqrt(gx * gx + gy * gy)

d_fine = fbm_2d(TX, TY, octaves=4, base_freq=28.0, seed_offset=201)
d_med  = fbm_2d(TX, TY, octaves=3, base_freq=10.0, seed_offset=301)

# Cores base semi-realistas
c_deep  = np.array([0.11, 0.14, 0.12], dtype=np.float32)
c_sand  = np.array([0.58, 0.50, 0.35], dtype=np.float32)
c_grass = np.array([0.21, 0.34, 0.14], dtype=np.float32)
c_lush  = np.array([0.15, 0.28, 0.10], dtype=np.float32)
c_dry   = np.array([0.36, 0.37, 0.18], dtype=np.float32)
c_rock  = np.array([0.36, 0.35, 0.33], dtype=np.float32)
c_path  = np.array([0.42, 0.33, 0.22], dtype=np.float32)

# Mistura de grama por ruido
alb = c_grass[None, None, :] * (1.0 - d_med[:, :, None] * 0.6) + c_lush[None, None, :] * (d_med[:, :, None] * 0.6)
dry_m = smoothstep(0.55, 0.85, d_fine) * smoothstep(3.0, 14.0, TH) * 0.55
alb = alb * (1.0 - dry_m[:, :, None]) + c_dry[None, None, :] * dry_m[:, :, None]

# Variaçao sutil de micro-detalhe
alb = alb * (0.84 + 0.32 * d_fine[:, :, None])

# Praia / margem arenosa perto da agua
sand_m = 1.0 - smoothstep(WATER_LEVEL + 0.2, WATER_LEVEL + 2.3 + d_med * 0.8, TH)
alb = alb * (1.0 - sand_m[:, :, None]) + (c_sand[None, None, :] * (0.82 + 0.30 * d_fine[:, :, None])) * sand_m[:, :, None]

# Fundo profundo da agua mais escuro
deep_m = 1.0 - smoothstep(WATER_LEVEL - 3.6, WATER_LEVEL - 0.1, TH)
alb = alb * (1.0 - deep_m[:, :, None]) + c_deep[None, None, :] * deep_m[:, :, None]

# Estrada de terra (acima da agua)
pd = dist_to_paths(TX, TY) + (d_fine - 0.5) * 1.1
path_m = (1.0 - smoothstep(1.8, 3.3, pd)) * smoothstep(WATER_LEVEL + 0.35, WATER_LEVEL + 1.0, TH)
alb = alb * (1.0 - path_m[:, :, None]) + (c_path[None, None, :] * (0.80 + 0.36 * d_fine[:, :, None])) * path_m[:, :, None]

# Rocha nas encostas ingremes e picos altos
rock_m = np.maximum(smoothstep(0.50, 0.92, slope), smoothstep(19.0, 31.0, TH) * 0.85)
rock_col = c_rock[None, None, :] * (0.76 + 0.45 * d_fine[:, :, None])
alb = alb * (1.0 - rock_m[:, :, None]) + rock_col * rock_m[:, :, None]

img_terrain = save_image("terrain_albedo", alb)

# 2. Madeira (tábuas horizontais)
W = 256
uv_y, uv_x = np.meshgrid(np.linspace(0, 1, W, dtype=np.float32), np.linspace(0, 1, W, dtype=np.float32), indexing="ij")
grain = 0.5 + 0.5 * np.sin((uv_y * 42.0 + np.sin(uv_x * 12.0) * 0.6) * math.pi)
planks = (np.sin(uv_y * 8.0 * math.pi) ** 2 < 0.04).astype(np.float32)
wood_rgb = np.zeros((W, W, 3), dtype=np.float32)
wood_rgb[:, :, 0] = 0.36 + 0.14 * grain
wood_rgb[:, :, 1] = 0.23 + 0.10 * grain
wood_rgb[:, :, 2] = 0.13 + 0.06 * grain
wood_rgb *= (1.0 - 0.55 * planks[:, :, None])
img_wood = save_image("wood_albedo", wood_rgb)

# 3. Casca de arvore
bark_g = 0.5 + 0.5 * np.sin((uv_x * 36.0 + np.sin(uv_y * 18.0) * 0.8) * math.pi)
bark_n = 0.5 + 0.5 * np.cos(uv_y * 22.0 * math.pi + uv_x * 6.0)
bark_rgb = np.zeros((W, W, 3), dtype=np.float32)
bark_rgb[:, :, 0] = 0.22 + 0.10 * bark_g * bark_n
bark_rgb[:, :, 1] = 0.15 + 0.07 * bark_g * bark_n
bark_rgb[:, :, 2] = 0.10 + 0.04 * bark_g
img_bark = save_image("bark_albedo", bark_rgb)

# 4. Pedra
st_n = fbm_2d(uv_x * MAP_SIZE - HALF, uv_y * MAP_SIZE - HALF, octaves=4, base_freq=10.0, seed_offset=601)
st_rgb = np.stack([0.36 + 0.22 * st_n, 0.35 + 0.21 * st_n, 0.33 + 0.19 * st_n], axis=-1)
img_stone = save_image("stone_albedo", st_rgb)

# 5. Telhados (3 cores de telha com filas escalonadas)
def make_roof_img(name, base_col):
    rows = 10.0
    ry_i = np.floor(uv_y * rows)
    ry_f = uv_y * rows - ry_i
    rx_f = (uv_x * 8.0 + 0.5 * (ry_i % 2)) % 1.0
    tile_var = 0.84 + 0.28 * np.sin((ry_i * 7.3 + np.floor(uv_x * 8.0 + 0.5 * (ry_i % 2)) * 13.7))
    seam = ((ry_f < 0.09) | (rx_f < 0.06)).astype(np.float32)
    shade = (0.78 + 0.22 * ry_f) * tile_var * (1.0 - 0.35 * seam)
    rgb = np.array(base_col, dtype=np.float32)[None, None, :] * shade[:, :, None]
    return save_image(name, rgb)

img_roof_terra = make_roof_img("roof_terracotta", (0.58, 0.22, 0.14))
img_roof_slate = make_roof_img("roof_slate",      (0.22, 0.25, 0.30))
img_roof_brown = make_roof_img("roof_brown",      (0.32, 0.22, 0.14))

# 6. Reboco das paredes (3 tons)
def make_wall_img(name, base_col):
    wn = fbm_2d(uv_x * MAP_SIZE - HALF, uv_y * MAP_SIZE - HALF, octaves=3, base_freq=14.0, seed_offset=hash(name) % 900)
    rgb = np.array(base_col, dtype=np.float32)[None, None, :] * (0.88 + 0.22 * wn[:, :, None])
    return save_image(name, rgb)

img_wall_cream = make_wall_img("wall_cream", (0.80, 0.76, 0.67))
img_wall_beige = make_wall_img("wall_beige", (0.74, 0.65, 0.53))
img_wall_sage  = make_wall_img("wall_sage",  (0.58, 0.64, 0.54))

# 7. Normal Map continuo (seamless) para a agua
NW = 512
wy, wx = np.meshgrid(np.linspace(0, 1, NW, endpoint=False, dtype=np.float32),
                     np.linspace(0, 1, NW, endpoint=False, dtype=np.float32), indexing="ij")
waves = [
    (2,  1, 0.35, 0.2),
    (-1, 3, 0.28, 1.1),
    (5, -2, 0.18, 2.4),
    (3,  6, 0.14, 0.7),
    (-7, 4, 0.10, 3.0),
    (9,  8, 0.07, 1.9),
    (-11,-5,0.05, 4.1),
]
dhdx = np.zeros((NW, NW), dtype=np.float32)
dhdy = np.zeros((NW, NW), dtype=np.float32)
for kx, ky, amp, ph in waves:
    ang = 2.0 * math.pi * (kx * wx + ky * wy) + ph
    c = np.cos(ang) * amp
    dhdx += c * kx
    dhdy += c * ky
strength = 0.065
nx = -dhdx * strength
ny = -dhdy * strength
nz = np.ones_like(nx)
inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
norm_rgb = np.stack([(nx * inv_l) * 0.5 + 0.5, (ny * inv_l) * 0.5 + 0.5, (nz * inv_l) * 0.5 + 0.5], axis=-1)
img_water_norm = save_image("water_normal", norm_rgb, colorspace="Non-Color")

# ---------------------------------------------------------
# Materiais PBR
# ---------------------------------------------------------
def set_in(bsdf, name, val):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val

def make_mat(name, color=(0.5, 0.5, 0.5), metallic=0.0, roughness=0.75, image=None, normal_img=None, alpha=1.0, transmission=0.0, ior=1.45, emission=None):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (300, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (0, 0)
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    set_in(bsdf, "Base Color", (*color, 1.0))
    set_in(bsdf, "Metallic", metallic)
    set_in(bsdf, "Roughness", roughness)
    set_in(bsdf, "Alpha", alpha)
    set_in(bsdf, "IOR", ior)
    if transmission > 0.0:
        set_in(bsdf, "Transmission Weight", transmission)
    if emission:
        set_in(bsdf, "Emission Color", (*emission[0], 1.0))
        set_in(bsdf, "Emission Strength", emission[1])
    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.location = (-350, 260)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal_img is not None:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = normal_img
        ntex.location = (-560, -180)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.65
        nmap.location = (-260, -180)
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if alpha < 1.0:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
    return mat

MATS = {
    "Terrain":         make_mat("Terrain",         roughness=0.92, image=img_terrain),
    "Wood":            make_mat("Wood",            roughness=0.78, image=img_wood),
    "WoodDark":        make_mat("WoodDark",        color=(0.18, 0.11, 0.07), roughness=0.82),
    "Bark":            make_mat("Bark",            roughness=0.92, image=img_bark),
    "Stone":           make_mat("Stone",           roughness=0.88, image=img_stone),
    "Wall_Cream":      make_mat("Wall_Cream",      roughness=0.86, image=img_wall_cream),
    "Wall_Beige":      make_mat("Wall_Beige",      roughness=0.86, image=img_wall_beige),
    "Wall_Sage":       make_mat("Wall_Sage",       roughness=0.86, image=img_wall_sage),
    "Roof_Terracotta": make_mat("Roof_Terracotta", roughness=0.68, image=img_roof_terra),
    "Roof_Slate":      make_mat("Roof_Slate",      roughness=0.58, image=img_roof_slate),
    "Roof_Brown":      make_mat("Roof_Brown",      roughness=0.72, image=img_roof_brown),
    "WindowGlass":     make_mat("WindowGlass",     color=(0.14, 0.24, 0.34), metallic=0.25, roughness=0.08, emission=((0.95, 0.72, 0.38), 0.35)),
    "Pine1":           make_mat("Pine1",           color=(0.09, 0.22, 0.10), roughness=0.84),
    "Pine2":           make_mat("Pine2",           color=(0.12, 0.27, 0.12), roughness=0.82),
    "Leaf1":           make_mat("Leaf1",           color=(0.16, 0.34, 0.11), roughness=0.78),
    "Leaf2":           make_mat("Leaf2",           color=(0.24, 0.38, 0.13), roughness=0.78),
    "LeafAutumn":      make_mat("LeafAutumn",      color=(0.56, 0.36, 0.11), roughness=0.80),
    "Bush":            make_mat("Bush",            color=(0.13, 0.28, 0.10), roughness=0.86),
    "Metal":           make_mat("Metal",           color=(0.14, 0.15, 0.17), metallic=0.85, roughness=0.35),
    "LanternGlow":     make_mat("LanternGlow",     color=(1.0,  0.82, 0.45), roughness=0.20, emission=((1.0, 0.78, 0.36), 3.0)),
    "Water":           make_mat("Water",           color=(0.05, 0.25, 0.31), metallic=0.06, roughness=0.06, normal_img=img_water_norm, alpha=0.72, transmission=0.45, ior=1.333),
}

# ---------------------------------------------------------
# MeshBuilder de alta velocidade (zero bpy.ops em loop)
# ---------------------------------------------------------
class MeshBuilder:
    def __init__(self, mat_names):
        self.mat_names = mat_names
        self.mat_idx = {n: i for i, n in enumerate(mat_names)}
        self.verts = []
        self.faces = []
        self.uvs = []
        self.mat_ids = []

    def add_v(self, x, y, z):
        idx = len(self.verts)
        self.verts.append((float(x), float(y), float(z)))
        return idx

    def add_face(self, idxs, mat_name, face_uvs):
        self.faces.append(tuple(idxs))
        self.mat_ids.append(self.mat_idx[mat_name])
        for u, v in face_uvs:
            self.uvs.append(float(u))
            self.uvs.append(float(v))

    def _xform(self, lx, ly, lz, ox, oy, oz, rot_z=0.0):
        c = math.cos(rot_z)
        s = math.sin(rot_z)
        return (ox + lx * c - ly * s, oy + lx * s + ly * c, oz + lz)

    def add_box(self, ox, oy, oz, sx, sy, sz, mat_name, rot_z=0.0, uv_scale=0.35):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        pts = [
            (-hx, -hy, -hz), ( hx, -hy, -hz), ( hx,  hy, -hz), (-hx,  hy, -hz),
            (-hx, -hy,  hz), ( hx, -hy,  hz), ( hx,  hy,  hz), (-hx,  hy,  hz),
        ]
        vi = [self.add_v(*self._xform(px, py, pz, ox, oy, oz, rot_z)) for px, py, pz in pts]
        ux, uy, uz = sx * uv_scale, sy * uv_scale, sz * uv_scale
        self.add_face((vi[0], vi[3], vi[2], vi[1]), mat_name, ((0,0),(0,uy),(ux,uy),(ux,0)))
        self.add_face((vi[4], vi[5], vi[6], vi[7]), mat_name, ((0,0),(ux,0),(ux,uy),(0,uy)))
        self.add_face((vi[0], vi[1], vi[5], vi[4]), mat_name, ((0,0),(ux,0),(ux,uz),(0,uz)))
        self.add_face((vi[2], vi[3], vi[7], vi[6]), mat_name, ((0,0),(ux,0),(ux,uz),(0,uz)))
        self.add_face((vi[3], vi[0], vi[4], vi[7]), mat_name, ((0,0),(uy,0),(uy,uz),(0,uz)))
        self.add_face((vi[1], vi[2], vi[6], vi[5]), mat_name, ((0,0),(uy,0),(uy,uz),(0,uz)))

    def add_box_local(self, hx0, hy0, hz0, lx, ly, lz, sx, sy, sz, mat_name, rot_z=0.0, uv_scale=0.35):
        px, py, pz = self._xform(lx, ly, lz, hx0, hy0, hz0, rot_z)
        self.add_box(px, py, pz, sx, sy, sz, mat_name, rot_z=rot_z, uv_scale=uv_scale)

    def add_gable_roof(self, ox, oy, z_base, sx, sy, roof_h, roof_mat, gable_mat, rot_z=0.0, over=0.55):
        hx, hy = sx * 0.5 + over, sy * 0.5 + over
        pts = [
            (-hx, -hy, 0.0), ( hx, -hy, 0.0), (0.0, -hy, roof_h),
            (-hx,  hy, 0.0), ( hx,  hy, 0.0), (0.0,  hy, roof_h),
        ]
        vi = [self.add_v(*self._xform(px, py, pz, ox, oy, z_base, rot_z)) for px, py, pz in pts]
        slope_len = math.sqrt(hx * hx + roof_h * roof_h) * 0.42
        len_y = (hy * 2.0) * 0.42
        self.add_face((vi[0], vi[1], vi[2]), gable_mat, ((0,0),(1,0),(0.5,1)))
        self.add_face((vi[4], vi[3], vi[5]), gable_mat, ((0,0),(1,0),(0.5,1)))
        self.add_face((vi[1], vi[4], vi[5], vi[2]), roof_mat, ((0,0),(len_y,0),(len_y,slope_len),(0,slope_len)))
        self.add_face((vi[3], vi[0], vi[2], vi[5]), roof_mat, ((0,0),(len_y,0),(len_y,slope_len),(0,slope_len)))
        self.add_face((vi[0], vi[3], vi[4], vi[1]), "WoodDark", ((0,0),(0,1),(1,1),(1,0)))

    def add_frustum(self, ox, oy, z0, z1, r0, r1, segs, mat_name, jitter=0.0, tilt=(0.0, 0.0), close_bot=False):
        b_ring = []
        t_ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            j0 = 1.0 + (float(rng.uniform(-jitter, jitter)) if jitter > 0 else 0.0)
            j1 = 1.0 + (float(rng.uniform(-jitter * 0.6, jitter * 0.6)) if jitter > 0 else 0.0)
            jz = float(rng.uniform(-jitter * 0.35, jitter * 0.35)) if jitter > 0 else 0.0
            ca, sa = math.cos(ang), math.sin(ang)
            b_ring.append(self.add_v(ox + ca * r0 * j0, oy + sa * r0 * j0, z0 + jz))
            if r1 > 0.002:
                t_ring.append(self.add_v(ox + tilt[0] + ca * r1 * j1, oy + tilt[1] + sa * r1 * j1, z1))
        if r1 > 0.002:
            for k in range(segs):
                k2 = (k + 1) % segs
                u0, u1 = k / segs, (k + 1) / segs
                self.add_face((b_ring[k], b_ring[k2], t_ring[k2], t_ring[k]), mat_name, ((u0,0),(u1,0),(u1,1),(u0,1)))
            tc = self.add_v(ox + tilt[0], oy + tilt[1], z1)
            for k in range(segs):
                k2 = (k + 1) % segs
                self.add_face((tc, t_ring[k], t_ring[k2]), mat_name, ((0.5,0.5),(0,0),(1,0)))
        else:
            tip = self.add_v(ox + tilt[0], oy + tilt[1], z1)
            for k in range(segs):
                k2 = (k + 1) % segs
                self.add_face((b_ring[k], b_ring[k2], tip), mat_name, ((0,0),(1,0),(0.5,1)))
        if close_bot:
            bc = self.add_v(ox, oy, z0)
            for k in range(segs):
                k2 = (k + 1) % segs
                self.add_face((bc, b_ring[k2], b_ring[k]), mat_name, ((0.5,0.5),(1,0),(0,0)))

    def add_blob(self, cx, cy, cz, rx, ry, rz, mat_name, lat=4, lon=7, jitter=0.14):
        top = self.add_v(cx, cy, cz + rz)
        rings = []
        for i in range(1, lat):
            phi = math.pi * i / lat
            sp, cp = math.sin(phi), math.cos(phi)
            ring = []
            for j in range(lon):
                th = 2.0 * math.pi * j / lon
                jf = 1.0 + float(rng.uniform(-jitter, jitter))
                ring.append(self.add_v(cx + rx * jf * sp * math.cos(th),
                                       cy + ry * jf * sp * math.sin(th),
                                       cz + rz * jf * cp))
            rings.append(ring)
        bot = self.add_v(cx, cy, cz - rz)
        for j in range(lon):
            j2 = (j + 1) % lon
            self.add_face((top, rings[0][j], rings[0][j2]), mat_name, ((0.5,1),(0,0.7),(1,0.7)))
        for i in range(len(rings) - 1):
            for j in range(lon):
                j2 = (j + 1) % lon
                self.add_face((rings[i][j], rings[i+1][j], rings[i+1][j2], rings[i][j2]),
                              mat_name, ((0,0),(0,1),(1,1),(1,0)))
        last = rings[-1]
        for j in range(lon):
            j2 = (j + 1) % lon
            self.add_face((bot, last[j2], last[j]), mat_name, ((0.5,0),(1,0.3),(0,0.3)))

    def to_object(self, name, smooth=False):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        for mname in self.mat_names:
            mesh.materials.append(MATS[mname])
        if self.mat_ids:
            mesh.polygons.foreach_set("material_index", self.mat_ids)
        uv_layer = mesh.uv_layers.new(name="UVMap")
        if self.uvs:
            uv_layer.data.foreach_set("uv", self.uvs)
        if smooth:
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj

# ---------------------------------------------------------
# Limpa cena e cria o mapa
# ---------------------------------------------------------


# 1. TERRENO
print("Construindo terreno com morros, vale, rio e lago...")
t_builder = MeshBuilder(["Terrain"])
xs = np.linspace(-HALF, HALF, TERRAIN_RES + 1, dtype=np.float32)
ys = np.linspace(-HALF, HALF, TERRAIN_RES + 1, dtype=np.float32)
GY, GX = np.meshgrid(ys, xs, indexing="ij")
GH = terrain_height(GX, GY)

stride = TERRAIN_RES + 1
for j in range(stride):
    for i in range(stride):
        t_builder.add_v(float(GX[j, i]), float(GY[j, i]), float(GH[j, i]))

for j in range(TERRAIN_RES):
    v0_uv, v1_uv = j / TERRAIN_RES, (j + 1) / TERRAIN_RES
    for i in range(TERRAIN_RES):
        u0_uv, u1_uv = i / TERRAIN_RES, (i + 1) / TERRAIN_RES
        a = j * stride + i
        b = a + 1
        c = a + stride + 1
        d = a + stride
        t_builder.add_face((a, b, c, d), "Terrain", ((u0_uv, v0_uv), (u1_uv, v0_uv), (u1_uv, v1_uv), (u0_uv, v1_uv)))

obj_terrain = t_builder.to_object("Terrain", smooth=True)

# 2. AGUA (recortada apenas onde o terreno e baixo)
print("Construindo superficie da agua...")
w_builder = MeshBuilder(["Water"])
wxs = np.linspace(-HALF, HALF, WATER_RES + 1, dtype=np.float32)
wys = np.linspace(-HALF, HALF, WATER_RES + 1, dtype=np.float32)
WGY, WGX = np.meshgrid(wys, wxs, indexing="ij")
WGH = terrain_height(WGX, WGY)

w_vert_map = {}
def get_wv(j, i):
    key = (j, i)
    if key not in w_vert_map:
        w_vert_map[key] = w_builder.add_v(float(WGX[j, i]), float(WGY[j, i]), WATER_LEVEL)
    return w_vert_map[key]

water_quads = 0
uv_tile = 18.0
for j in range(WATER_RES):
    for i in range(WATER_RES):
        if min(float(WGH[j, i]), float(WGH[j, i+1]), float(WGH[j+1, i+1]), float(WGH[j+1, i])) < WATER_LEVEL + 0.55:
            a = get_wv(j, i)
            b = get_wv(j, i + 1)
            c = get_wv(j + 1, i + 1)
            d = get_wv(j + 1, i)
            u0 = (i / WATER_RES) * uv_tile
            u1 = ((i + 1) / WATER_RES) * uv_tile
            v0 = (j / WATER_RES) * uv_tile
            v1 = ((j + 1) / WATER_RES) * uv_tile
            w_builder.add_face((a, b, c, d), "Water", ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
            water_quads += 1

obj_water = w_builder.to_object("Water_Surface", smooth=True)

# 3. CASAS DETALHADAS
print(f"Construindo {len(HOUSE_SITES)} casas na vila...")
h_builder = MeshBuilder([
    "Wall_Cream", "Wall_Beige", "Wall_Sage", "Wood", "WoodDark",
    "Stone", "Roof_Terracotta", "Roof_Slate", "Roof_Brown", "WindowGlass", "Metal", "LanternGlow"
])

def add_window(hx, hy, hz, lx, ly, lz, w, h, rot_z, on_axis_x=False):
    if on_axis_x:
        h_builder.add_box_local(hx, hy, hz, lx, ly, lz, 0.14, w, h, "WindowGlass", rot_z=rot_z)
        h_builder.add_box_local(hx, hy, hz, lx, ly, lz + h * 0.5 + 0.05, 0.22, w + 0.20, 0.10, "WoodDark", rot_z=rot_z)
        h_builder.add_box_local(hx, hy, hz, lx, ly, lz - h * 0.5 - 0.05, 0.24, w + 0.26, 0.10, "WoodDark", rot_z=rot_z)
        h_builder.add_box_local(hx, hy, hz, lx, ly, lz, 0.18, 0.06, h, "WoodDark", rot_z=rot_z)
    else:
        h_builder.add_box_local(hx, hy, hz, lx, ly, lz, w, 0.14, h, "WindowGlass", rot_z=rot_z)
        h_builder.add_box_local(hx, hy, hz, lx, ly, lz + h * 0.5 + 0.05, w + 0.20, 0.22, 0.10, "WoodDark", rot_z=rot_z)
        h_builder.add_box_local(hx, hy, hz, lx, ly, lz - h * 0.5 - 0.05, w + 0.26, 0.24, 0.10, "WoodDark", rot_z=rot_z)
        h_builder.add_box_local(hx, hy, hz, lx, ly, lz, 0.06, 0.18, h, "WoodDark", rot_z=rot_z)
        h_builder.add_box_local(hx, hy, hz, lx - w * 0.5 - 0.16, ly, lz, 0.24, 0.18, h, "WoodDark", rot_z=rot_z)
        h_builder.add_box_local(hx, hy, hz, lx + w * 0.5 + 0.16, ly, lz, 0.24, 0.18, h, "WoodDark", rot_z=rot_z)

for hx, hy, hz, rot_z, tpl in HOUSE_SITES:
    wall_mat, roof_mat, w, d, wall_h, roof_h, has_porch, has_chimney = tpl
    # Base de pedra (enterrada 2.2m para nunca flutuar em inclinacoes)
    h_builder.add_box_local(hx, hy, hz, 0.0, 0.0, -0.82, w + 0.32, d + 0.32, 2.75, "Stone", rot_z=rot_z, uv_scale=0.35)
    # Corpo principal
    h_builder.add_box_local(hx, hy, hz, 0.0, 0.0, 0.55 + wall_h * 0.5, w, d, wall_h, wall_mat, rot_z=rot_z, uv_scale=0.35)
    # Vigas nos cantos
    for sx_sign in (-1, 1):
        for sy_sign in (-1, 1):
            h_builder.add_box_local(hx, hy, hz, sx_sign * (w * 0.5), sy_sign * (d * 0.5), 0.55 + wall_h * 0.5, 0.26, 0.26, wall_h + 0.06, "WoodDark", rot_z=rot_z)
    # Faixa de madeira superior
    h_builder.add_box_local(hx, hy, hz, 0.0, 0.0, 0.55 + wall_h - 0.08, w + 0.18, d + 0.18, 0.16, "WoodDark", rot_z=rot_z)
    # Telhado duas aguas com beiral
    h_builder.add_gable_roof(hx, hy, hz + 0.55 + wall_h, w, d, roof_h, roof_mat, wall_mat, rot_z=rot_z, over=0.58)
    # Cumeeira
    h_builder.add_box_local(hx, hy, hz, 0.0, 0.0, 0.55 + wall_h + roof_h + 0.05, 0.24, d + 1.24, 0.16, "WoodDark", rot_z=rot_z)
    # Porta frontal (-Y)
    door_w, door_h = 1.15, 2.15
    h_builder.add_box_local(hx, hy, hz, 0.0, -d * 0.5 - 0.02, 0.55 + door_h * 0.5, door_w, 0.16, door_h, "Wood", rot_z=rot_z)
    h_builder.add_box_local(hx, hy, hz, -door_w * 0.5 - 0.06, -d * 0.5 - 0.05, 0.55 + door_h * 0.5, 0.12, 0.22, door_h + 0.14, "WoodDark", rot_z=rot_z)
    h_builder.add_box_local(hx, hy, hz,  door_w * 0.5 + 0.06, -d * 0.5 - 0.05, 0.55 + door_h * 0.5, 0.12, 0.22, door_h + 0.14, "WoodDark", rot_z=rot_z)
    h_builder.add_box_local(hx, hy, hz, 0.0, -d * 0.5 - 0.05, 0.55 + door_h + 0.08, door_w + 0.28, 0.24, 0.12, "WoodDark", rot_z=rot_z)
    # Macaneta e lanterna ao lado da porta
    h_builder.add_box_local(hx, hy, hz, 0.36, -d * 0.5 - 0.13, 0.55 + 1.0, 0.08, 0.08, 0.08, "Metal", rot_z=rot_z)
    h_builder.add_box_local(hx, hy, hz, 0.92, -d * 0.5 - 0.20, 0.55 + 1.95, 0.16, 0.16, 0.24, "LanternGlow", rot_z=rot_z)
    h_builder.add_box_local(hx, hy, hz, 0.92, -d * 0.5 - 0.14, 0.55 + 2.12, 0.22, 0.26, 0.07, "Metal", rot_z=rot_z)
    # Janelas
    win_z = 0.55 + 1.75
    add_window(hx, hy, hz, -w * 0.29, -d * 0.5 - 0.02, win_z, 1.05, 1.15, rot_z)
    add_window(hx, hy, hz,  w * 0.29, -d * 0.5 - 0.02, win_z, 1.05, 1.15, rot_z)
    add_window(hx, hy, hz, -w * 0.25,  d * 0.5 + 0.02, win_z, 1.05, 1.15, rot_z)
    add_window(hx, hy, hz,  w * 0.25,  d * 0.5 + 0.02, win_z, 1.05, 1.15, rot_z)
    add_window(hx, hy, hz, -w * 0.5 - 0.02, 0.0, win_z, 1.15, 1.10, rot_z, on_axis_x=True)
    add_window(hx, hy, hz,  w * 0.5 + 0.02, 0.0, win_z, 1.15, 1.10, rot_z, on_axis_x=True)
    # Chamine de pedra
    if has_chimney:
        ch_h = roof_h + 1.35
        h_builder.add_box_local(hx, hy, hz, w * 0.26, d * 0.16, 0.55 + wall_h + ch_h * 0.5 - 0.15, 0.85, 0.85, ch_h, "Stone", rot_z=rot_z, uv_scale=0.5)
        h_builder.add_box_local(hx, hy, hz, w * 0.26, d * 0.16, 0.55 + wall_h + ch_h - 0.05, 1.05, 1.05, 0.18, "Stone", rot_z=rot_z, uv_scale=0.5)
    # Varanda frontal
    if has_porch:
        pd = 1.9
        h_builder.add_box_local(hx, hy, hz, 0.0, -d * 0.5 - pd * 0.5, -0.42, w * 0.72, pd, 1.85, "Wood", rot_z=rot_z, uv_scale=0.5)
        h_builder.add_box_local(hx, hy, hz, 0.0, -d * 0.5 - pd - 0.35, 0.18, 1.8, 0.75, 0.36, "Stone", rot_z=rot_z)
        for sx_s in (-1, 1):
            px_l = sx_s * (w * 0.33)
            h_builder.add_box_local(hx, hy, hz, px_l, -d * 0.5 - pd + 0.15, 1.65, 0.18, 0.18, 2.35, "WoodDark", rot_z=rot_z)
            h_builder.add_box_local(hx, hy, hz, px_l * 0.72, -d * 0.5 - pd + 0.15, 0.92, w * 0.20, 0.10, 0.10, "WoodDark", rot_z=rot_z)
        h_builder.add_box_local(hx, hy, hz, 0.0, -d * 0.5 - pd * 0.5 - 0.15, 2.75, w * 0.74, pd + 0.45, 0.16, roof_mat, rot_z=rot_z, uv_scale=0.45)
    # Caixotes decorativos ao lado da casa
    h_builder.add_box_local(hx, hy, hz, -w * 0.5 - 0.85, -d * 0.25, 0.42, 0.84, 0.84, 0.84, "Wood", rot_z=rot_z + 0.15, uv_scale=0.8)
    h_builder.add_box_local(hx, hy, hz, -w * 0.5 - 0.85, -d * 0.25, 1.18, 0.62, 0.62, 0.62, "WoodDark", rot_z=rot_z - 0.25, uv_scale=0.8)

obj_houses = h_builder.to_object("Houses", smooth=False)

# 4. PROPS: PIER NO LAGO + PONTE NO RIO + CERCAS + POSTES DE LUZ
p_builder = MeshBuilder(["Wood", "WoodDark", "Stone", "Metal", "LanternGlow"])

# Pier no lago
deck_z = WATER_LEVEL + 0.72
dock_len = dock_start_y - dock_end_y
num_planks = int(dock_len / 0.42)
for k in range(num_planks):
    py = dock_start_y - k * 0.42 - 0.2
    p_builder.add_box(DOCK_X, py, deck_z, 3.4, 0.36, 0.10, "Wood", uv_scale=0.6)
for sx_s in (-1.45, 1.45):
    p_builder.add_box(DOCK_X + sx_s, (dock_start_y + dock_end_y) * 0.5, deck_z - 0.16, 0.20, dock_len, 0.22, "WoodDark")
    for py in np.linspace(dock_start_y - 0.6, dock_end_y + 0.4, 5):
        p_builder.add_frustum(DOCK_X + sx_s, float(py), -4.5, deck_z + 0.82, 0.14, 0.13, 8, "WoodDark")
# Lanterna na ponta do pier
p_builder.add_box(DOCK_X + 1.45, dock_end_y + 0.4, deck_z + 1.55, 0.14, 0.14, 1.55, "WoodDark")
p_builder.add_box(DOCK_X + 1.45, dock_end_y + 0.4, deck_z + 2.40, 0.24, 0.24, 0.30, "LanternGlow")
p_builder.add_box(DOCK_X + 1.45, dock_end_y + 0.4, deck_z + 2.60, 0.34, 0.34, 0.08, "Metal")

# Ponte arqueada de madeira sobre o rio
by0, by1 = BRIDGE_YS
bz0, bz1 = BRIDGE_ZS
br_len = by1 - by0
br_steps = max(12, int(br_len / 0.55))
for k in range(br_steps):
    t = (k + 0.5) / br_steps
    py = by0 + br_len * t
    pz = bz0 + (bz1 - bz0) * t + 1.55 * math.sin(math.pi * t)
    p_builder.add_box(BRIDGE_X, py, pz, 4.2, 0.50, 0.14, "Wood", uv_scale=0.55)
    for sx_s in (-1.95, 1.95):
        p_builder.add_box(BRIDGE_X + sx_s, py, pz - 0.18, 0.22, 0.60, 0.24, "WoodDark")
        if k % 3 == 0 or k == br_steps - 1:
            p_builder.add_frustum(BRIDGE_X + sx_s, py, -3.5, pz + 1.05, 0.13, 0.12, 7, "WoodDark")
            if k + 3 <= br_steps:
                t2 = min(1.0, (k + 3.5) / br_steps)
                py2 = by0 + br_len * t2
                pz2 = bz0 + (bz1 - bz0) * t2 + 1.55 * math.sin(math.pi * t2)
                p_builder.add_box(BRIDGE_X + sx_s, (py + py2) * 0.5, (pz + pz2) * 0.5 + 0.96, 0.12, abs(py2 - py) + 0.15, 0.11, "WoodDark")
                p_builder.add_box(BRIDGE_X + sx_s, (py + py2) * 0.5, (pz + pz2) * 0.5 + 0.52, 0.08, abs(py2 - py) + 0.10, 0.08, "Wood")

# Postes de luz simples perto da estrada da vila
for lx, ly in [(-18.0, 26.5), (0.0, 26.5), (18.0, 26.5)]:
    lz = float(terrain_height(lx, ly))
    if lz > WATER_LEVEL + 0.8:
        p_builder.add_frustum(lx, ly, lz - 0.3, lz + 3.6, 0.10, 0.08, 7, "WoodDark")
        p_builder.add_box(lx, ly - 0.32, lz + 3.45, 0.10, 0.72, 0.10, "WoodDark")
        p_builder.add_box(lx, ly - 0.62, lz + 3.22, 0.22, 0.22, 0.28, "LanternGlow")
        p_builder.add_box(lx, ly - 0.62, lz + 3.40, 0.32, 0.32, 0.08, "Metal")

obj_props = p_builder.to_object("Props_Dock_Bridge", smooth=False)

# 5. FLORESTA (220 arvores + 90 arbustos) E PEDRAS (85 rochedos)
print("Plantando floresta, arbustos e pedras...")
f_builder = MeshBuilder(["Bark", "Pine1", "Pine2", "Leaf1", "Leaf2", "LeafAutumn", "Bush"])
r_builder = MeshBuilder(["Stone"])

def is_clear_for_tree(tx, ty):
    if abs(tx) > HALF - 5.0 or abs(ty) > HALF - 5.0:
        return False
    tz = float(terrain_height(tx, ty))
    if tz < WATER_LEVEL + 0.95:
        return False
    # Nao planta dentro das casas nem muito perto das portas
    for hx, hy, _, _, tpl in HOUSE_SITES:
        if math.hypot(tx - hx, ty - hy) < max(tpl[2], tpl[3]) * 0.75 + 4.8:
            return False
    # Nao planta em cima da estrada
    if float(dist_to_paths(np.array([tx], dtype=np.float32), np.array([ty], dtype=np.float32))[0]) < 4.2:
        return False
    # Nao planta em cima do pier ou ponte
    if abs(tx - DOCK_X) < 3.5 and (dock_end_y - 2.0) <= ty <= (dock_start_y + 3.0):
        return False
    if abs(tx - BRIDGE_X) < 4.5 and (BRIDGE_YS[0] - 3.0) <= ty <= (BRIDGE_YS[1] + 3.0):
        return False
    # Evita paredoes extremamente ingremes
    sx = (float(terrain_height(tx + 1.0, ty)) - float(terrain_height(tx - 1.0, ty))) * 0.5
    sy = (float(terrain_height(tx, ty + 1.0)) - float(terrain_height(tx, ty - 1.0))) * 0.5
    if math.hypot(sx, sy) > 0.80:
        return False
    return True

def add_pine(x, y, z, scale):
    h_trunk = 8.2 * scale
    r_base = 0.30 * scale
    lean_x = float(rng.uniform(-0.22, 0.22))
    lean_y = float(rng.uniform(-0.22, 0.22))
    f_builder.add_frustum(x, y, z - 0.55, z + h_trunk * 0.85, r_base, 0.06 * scale, 6, "Bark", tilt=(lean_x, lean_y))
    p_mat = "Pine1" if rng.random() < 0.55 else "Pine2"
    tiers = [
        (0.24, 0.52, 2.35, 0.38),
        (0.40, 0.68, 2.00, 0.32),
        (0.56, 0.82, 1.62, 0.26),
        (0.70, 0.94, 1.24, 0.20),
        (0.84, 1.08, 0.84, 0.0),
    ]
    for z0f, z1f, r0, r1 in tiers:
        f_builder.add_frustum(
            x + lean_x * z0f, y + lean_y * z0f,
            z + h_trunk * z0f, z + h_trunk * z1f,
            r0 * scale, r1 * scale, 8, p_mat, jitter=0.14
        )

def add_broadleaf(x, y, z, scale):
    h_trunk = 5.4 * scale
    lean_x = float(rng.uniform(-0.32, 0.32))
    lean_y = float(rng.uniform(-0.32, 0.32))
    f_builder.add_frustum(x, y, z - 0.55, z + h_trunk * 0.82, 0.34 * scale, 0.14 * scale, 6, "Bark", tilt=(lean_x, lean_y))
    top_x, top_y, top_z = x + lean_x, y + lean_y, z + h_trunk * 0.80
    roll = rng.random()
    l_mat = "LeafAutumn" if roll < 0.14 else ("Leaf1" if roll < 0.60 else "Leaf2")
    f_builder.add_blob(top_x, top_y, top_z + 1.15 * scale, 2.25 * scale, 2.15 * scale, 1.85 * scale, l_mat, lat=4, lon=7, jitter=0.16)
    for b in range(4):
        ang = 2.0 * math.pi * b / 4.0 + float(rng.uniform(-0.4, 0.4))
        ox = math.cos(ang) * 1.45 * scale
        oy = math.sin(ang) * 1.45 * scale
        oz = float(rng.uniform(0.15, 0.95)) * scale
        f_builder.add_blob(top_x + ox, top_y + oy, top_z + oz, 1.45 * scale, 1.38 * scale, 1.15 * scale, l_mat, lat=3, lon=6, jitter=0.18)

tree_positions = []
attempts = 0
TARGET_TREES = 220
while len(tree_positions) < TARGET_TREES and attempts < 4500:
    attempts += 1
    tx = float(rng.uniform(-HALF + 8.0, HALF - 8.0))
    ty = float(rng.uniform(-HALF + 8.0, HALF - 8.0))
    if not is_clear_for_tree(tx, ty):
        continue
    # Densidade menor no centro da vila, maior nas florestas/morros
    if math.hypot(tx - 2.0, ty - 34.0) < 28.0 and rng.random() < 0.72:
        continue
    # Espacamento minimo entre troncos
    too_close = False
    for px, py in tree_positions:
        if (tx - px) ** 2 + (ty - py) ** 2 < 24.0:
            too_close = True
            break
    if too_close:
        continue
    tree_positions.append((tx, ty))
    tz = float(terrain_height(tx, ty))
    sc = float(rng.uniform(0.78, 1.42))
    # Mais pinheiros nos morros altos, mais arvores frondosas perto do vale
    if tz > 9.5 or rng.random() < 0.56:
        add_pine(tx, ty, tz, sc)
    else:
        add_broadleaf(tx, ty, tz, sc)

# Arbustos
bushes_added = 0
for _ in range(420):
    if bushes_added >= 90:
        break
    bx = float(rng.uniform(-HALF + 10.0, HALF - 10.0))
    by = float(rng.uniform(-HALF + 10.0, HALF - 10.0))
    if not is_clear_for_tree(bx, by):
        continue
    bz = float(terrain_height(bx, by))
    sc = float(rng.uniform(0.65, 1.35))
    f_builder.add_blob(bx, by, bz + 0.35 * sc, 0.95 * sc, 0.92 * sc, 0.62 * sc, "Bush", lat=3, lon=6, jitter=0.22)
    bushes_added += 1

obj_forest = f_builder.to_object("Forest", smooth=False)

# Pedras e rochedos (margens do lago, rio e encostas)
rocks_added = 0
for _ in range(600):
    if rocks_added >= 85:
        break
    rx = float(rng.uniform(-HALF + 10.0, HALF - 10.0))
    ry = float(rng.uniform(-HALF + 10.0, HALF - 10.0))
    rz = float(terrain_height(rx, ry))
    # Evita meio das casas
    if any(math.hypot(rx - hx, ry - hy) < 7.5 for hx, hy, _, _, _ in HOUSE_SITES):
        continue
    if rz < WATER_LEVEL - 0.6:
        continue
    # Favorece margens e encostas
    near_shore = abs(rz - WATER_LEVEL) < 2.2
    if not near_shore and rng.random() < 0.55:
        continue
    sc = float(rng.uniform(0.65, 2.8)) if not near_shore else float(rng.uniform(0.55, 1.8))
    r_builder.add_blob(rx, ry, rz + sc * 0.12, sc * float(rng.uniform(0.9, 1.35)), sc * float(rng.uniform(0.8, 1.25)), sc * float(rng.uniform(0.45, 0.78)), "Stone", lat=3, lon=6, jitter=0.25)
    rocks_added += 1

obj_rocks = r_builder.to_object("Rocks", smooth=False)

# ---------------------------------------------------------
# Iluminacao e Camera de Preview (para abrir no Blender)
# ---------------------------------------------------------
world = bpy.data.worlds.new("MapSky")
bpy.context.scene.world = world
world.use_nodes = True
wnodes = world.node_tree.nodes
wlinks = world.node_tree.links
wnodes.clear()
w_out = wnodes.new("ShaderNodeOutputWorld")
w_bg = wnodes.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.65
try:
    sky = wnodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(28)
    sky.sun_rotation = math.radians(125)
    wlinks.new(sky.outputs["Color"], w_bg.inputs["Color"])
except Exception:
    w_bg.inputs["Color"].default_value = (0.42, 0.66, 0.92, 1.0)
wlinks.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

sun_data = bpy.data.lights.new("Sun", type="SUN")
sun_data.energy = 3.8
sun_data.angle = math.radians(1.5)
sun_data.color = (1.0, 0.95, 0.86)
sun_obj = bpy.data.objects.new("Sun", sun_data)
sun_obj.rotation_euler = (math.radians(52), math.radians(18), math.radians(-38))
bpy.context.collection.objects.link(sun_obj)

cam_data = bpy.data.cameras.new("PreviewCam")
cam_data.lens = 28.0
cam_data.clip_end = 500.0
cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
cam_obj.location = (48.0, -48.0, 26.0)
cam_obj.rotation_euler = (math.radians(72), 0.0, math.radians(40))
bpy.context.collection.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj

# ---------------------------------------------------------
# Exportacao glTF (.glb separado para cenario e agua) + .blend
# ---------------------------------------------------------
def export_selected_glb(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=path,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )

map_glb = os.path.join(OUT_DIR, f"{MAP_NAME}.glb")
water_glb = os.path.join(OUT_DIR, f"{MAP_NAME}_agua.glb")
blend_path = os.path.join(OUT_DIR, f"{MAP_NAME}_preview.blend")
info_path = os.path.join(OUT_DIR, f"{MAP_NAME}_info.txt")

export_selected_glb([obj_terrain, obj_houses, obj_props, obj_forest, obj_rocks], map_glb)
export_selected_glb([obj_water], water_glb)
bpy.ops.wm.save_as_mainfile(filepath=blend_path)

# Ponto de spawn seguro na estrada da vila (convertido para Raylib Y-up: x, z_blender, -y_blender)
sp_bx, sp_by = 0.0, 25.5
sp_bz = float(terrain_height(sp_bx, sp_by)) + 1.8
with open(info_path, "w", encoding="utf-8") as f:
    f.write(f"SEED={SEED}\n")
    f.write(f"MAP_SIZE={MAP_SIZE}\n")
    f.write(f"WATER_LEVEL_Y={WATER_LEVEL:.2f}\n")
    f.write(f"SPAWN_RAYLIB={sp_bx:.2f},{sp_bz:.2f},{-sp_by:.2f}\n")
    f.write(f"HOUSES={len(HOUSE_SITES)}\n")
    f.write(f"TREES={len(tree_positions)}\n")
    f.write(f"BUSHES={bushes_added}\n")
    f.write(f"ROCKS={rocks_added}\n")
    for idx, (hx, hy, hz, r, tpl) in enumerate(HOUSE_SITES):
        f.write(f"HOUSE_{idx}={hx:.2f},{hz:.2f},{-hy:.2f},{math.degrees(r):.1f},{tpl[0]},{tpl[1]}\n")

print(f"=== MAPA '{MAP_NAME}' GERADO (seed={SEED}) ===")
print(f"  Casas: {len(HOUSE_SITES)} | Arvores: {len(tree_positions)} | Arbustos: {bushes_added} | Pedras: {rocks_added} | Quads de agua: {water_quads}")
print(f"  Cenario GLB: {map_glb}")
print(f"  Agua GLB:    {water_glb}")
print(f"  Blender:     {blend_path}")
print(f"  Info/Spawn:  {info_path}")