import bpy, os, math, bmesh

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 15

def make_mat(name, color, metallic=0.0, roughness=0.5, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat

def apply_bevel(obj, width=0.003, segments=2):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)

def add_box(root, name, loc, scale, mat, rot=(0, 0, 0), bevel=0.003, segs=2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        apply_bevel(obj, width=bevel, segments=segs)
    obj.data.materials.append(mat)
    obj.parent = root
    return obj

def add_cyl(root, name, loc, radius, depth, mat, rot=(math.radians(90), 0, 0), verts=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    obj.parent = root
    return obj

def add_recoil_anim(root, back=-0.06, up=0.015, rot_x=0.14):
    root.location = (0, 0, 0)
    root.rotation_euler = (0, 0, 0)
    root.keyframe_insert(data_path="location", frame=1)
    root.keyframe_insert(data_path="rotation_euler", frame=1)
    root.location = (0, back, up)
    root.rotation_euler = (rot_x, 0, 0)
    root.keyframe_insert(data_path="location", frame=3)
    root.keyframe_insert(data_path="rotation_euler", frame=3)
    root.location = (0, 0, 0)
    root.rotation_euler = (0, 0, 0)
    root.keyframe_insert(data_path="location", frame=15)
    root.keyframe_insert(data_path="rotation_euler", frame=15)

# ==========================================================
# 1. AK-47 TÁTICA (ak47.glb)
# ==========================================================
reset_scene()
mat_gunmetal = make_mat("GunMetal",   (0.11, 0.12, 0.14), metallic=0.90, roughness=0.30)
mat_steel    = make_mat("Steel",      (0.55, 0.57, 0.60), metallic=0.95, roughness=0.22)
mat_wood     = make_mat("WoodAK",     (0.45, 0.19, 0.07), metallic=0.0,  roughness=0.42)
mat_bakelite = make_mat("Bakelite",   (0.32, 0.11, 0.05), metallic=0.0,  roughness=0.36)
mat_mag      = make_mat("MagBlack",   (0.08, 0.08, 0.09), metallic=0.60, roughness=0.40)
mat_red      = make_mat("RedDotGlow", (1.0,  0.04, 0.04), emission=(1.0, 0.04, 0.04), emission_strength=6.0)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
root = bpy.context.active_object
root.name = "AK47_Root"

# Receiver e tampa abaulada
add_box(root, "Receiver",     (0.0, -0.02, 0.0),     (0.044, 0.30, 0.060), mat_gunmetal, bevel=0.004)
add_box(root, "DustCover",    (0.0, -0.04, 0.036),   (0.040, 0.25, 0.025), mat_gunmetal, bevel=0.009, segs=3)
add_box(root, "Selector",     (0.024, -0.06, 0.008), (0.006, 0.10, 0.014), mat_gunmetal, rot=(0.08, 0, 0), bevel=0.001)
add_box(root, "BoltCarrier",  (0.023, 0.03, 0.018),  (0.012, 0.12, 0.020), mat_steel, bevel=0.002)
add_box(root, "ChargeHandle", (0.038, 0.065, 0.018), (0.026, 0.014, 0.012), mat_steel, bevel=0.003)

# Guarda-mão de madeira com ranhuras
add_box(root, "HG_Lower",  (0.0, 0.22, -0.004), (0.048, 0.19, 0.044), mat_wood, bevel=0.007, segs=3)
add_box(root, "HG_Upper",  (0.0, 0.22,  0.036), (0.040, 0.16, 0.026), mat_wood, bevel=0.008, segs=3)
add_box(root, "HG_BandF",  (0.0, 0.315, 0.012), (0.046, 0.018, 0.060), mat_gunmetal, bevel=0.002)
add_box(root, "HG_BandR",  (0.0, 0.125, 0.012), (0.048, 0.016, 0.056), mat_gunmetal, bevel=0.002)

# Cano, tubo de gás e quebra-chamas
add_cyl(root, "Barrel",      (0.0, 0.45, 0.008),  0.011, 0.48, mat_gunmetal)
add_cyl(root, "CleaningRod", (0.0, 0.42, -0.016), 0.004, 0.39, mat_steel)
add_cyl(root, "GasTube",     (0.0, 0.34, 0.040),  0.010, 0.16, mat_gunmetal)
add_box(root, "GasBlock",    (0.0, 0.42, 0.025),  (0.026, 0.036, 0.056), mat_gunmetal, bevel=0.003)
add_cyl(root, "MuzzleBrake", (0.0, 0.69, 0.008),  0.015, 0.052, mat_gunmetal, verts=12)

# Mira frontal
add_box(root, "FS_Base", (0.0, 0.60, 0.030),    (0.022, 0.032, 0.060), mat_gunmetal, bevel=0.002)
add_box(root, "FS_EarL", (-0.010, 0.60, 0.066), (0.004, 0.016, 0.026), mat_gunmetal, bevel=0.001)
add_box(root, "FS_EarR", ( 0.010, 0.60, 0.066), (0.004, 0.016, 0.026), mat_gunmetal, bevel=0.001)
add_cyl(root, "FS_Post", (0.0, 0.60, 0.064),    0.0025, 0.022, mat_steel, rot=(0, 0, 0), verts=8)

# Trilho Picatinny + Red Dot 3D
add_box(root, "SightRail", (0.0, -0.02, 0.052), (0.024, 0.15, 0.010), mat_gunmetal, bevel=0.001)
for i in range(6):
    add_box(root, f"RailTooth_{i}", (0.0, -0.08 + i * 0.024, 0.058), (0.024, 0.010, 0.004), mat_gunmetal, bevel=0.0005)
add_box(root, "SightBase",  (0.0, -0.02, 0.065), (0.036, 0.066, 0.014), mat_gunmetal, bevel=0.002)
add_box(root, "SightWallL", (-0.018, -0.02, 0.090), (0.006, 0.055, 0.042), mat_gunmetal, bevel=0.002)
add_box(root, "SightWallR", ( 0.018, -0.02, 0.090), (0.006, 0.055, 0.042), mat_gunmetal, bevel=0.002)
add_box(root, "SightTop",   ( 0.0,   -0.02, 0.111), (0.042, 0.055, 0.007), mat_gunmetal, bevel=0.002)
bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=8, radius=0.0032, location=(0.0, -0.015, 0.090))
dot = bpy.context.active_object; dot.name = "RedDot"; dot.data.materials.append(mat_red); dot.parent = root

# Coronha ergonômica + empunhadura + gatilho
add_box(root, "Stock_Main",  (0.0, -0.31, -0.018), (0.038, 0.28, 0.058), mat_wood, rot=(0.14, 0, 0), bevel=0.006)
add_box(root, "Stock_Low",   (0.0, -0.33, -0.054), (0.036, 0.25, 0.038), mat_wood, rot=(0.22, 0, 0), bevel=0.005)
add_box(root, "Stock_Butt",  (0.0, -0.45, -0.048), (0.040, 0.018, 0.118), mat_gunmetal, rot=(0.08, 0, 0), bevel=0.003)
add_box(root, "Grip",        (0.0, -0.11, -0.082), (0.030, 0.050, 0.125), mat_bakelite, rot=(-0.36, 0, 0), bevel=0.005)
add_box(root, "TrigGuard",   (0.0, -0.045, -0.048),(0.018, 0.075, 0.006), mat_gunmetal, bevel=0.001)
add_box(root, "Trigger",     (0.0, -0.055, -0.036),(0.006, 0.010, 0.026), mat_steel, rot=(-0.2, 0, 0), bevel=0.001)

# Carregador banana curvado (6 segmentos suaves)
for i in range(6):
    t = i / 5.0
    y = 0.055 + (t * t) * 0.095
    z = -0.048 - t * 0.195
    rot_x = 0.12 + t * 0.46
    add_box(root, f"Mag_{i}", (0.0, y, z), (0.031, 0.056, 0.052), mat_mag, rot=(rot_x, 0, 0), bevel=0.003)

add_recoil_anim(root, back=-0.05, up=0.012, rot_x=0.12)
bpy.ops.export_scene.gltf(filepath=os.path.abspath("assets/models/ak47.glb"), export_format='GLB', export_animations=True, export_yup=True)

# ==========================================================
# 2. SNIPER AWM TÁTICA (sniper.glb)
# ==========================================================
reset_scene()
mat_olive = make_mat("AWM_Olive", (0.20, 0.27, 0.18), metallic=0.10, roughness=0.60)
mat_dark  = make_mat("AWM_Metal", (0.09, 0.10, 0.11), metallic=0.92, roughness=0.28)
mat_steel = make_mat("AWM_Steel", (0.58, 0.60, 0.64), metallic=0.95, roughness=0.20)
mat_lens  = make_mat("AWM_Lens",  (0.10, 0.65, 1.00), metallic=0.20, roughness=0.05, emission=(0.05, 0.35, 0.6), emission_strength=1.5)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
root = bpy.context.active_object
root.name = "Sniper_Root"

# Chassi e coronha tática recortada
add_box(root, "Chassis",    (0.0, -0.02, 0.0),    (0.052, 0.54, 0.072), mat_olive, bevel=0.006)
add_box(root, "Forend",     (0.0, 0.28, -0.004),  (0.048, 0.24, 0.056), mat_olive, bevel=0.006)
add_box(root, "Stock_Top",  (0.0, -0.40, 0.012),  (0.044, 0.26, 0.036), mat_olive, bevel=0.005)
add_box(root, "Stock_Bot",  (0.0, -0.40, -0.048), (0.042, 0.26, 0.030), mat_olive, bevel=0.005)
add_box(root, "Stock_Pad",  (0.0, -0.535, -0.018),(0.046, 0.022, 0.115), mat_dark, bevel=0.004)
add_box(root, "CheekRest",  (0.0, -0.38, 0.040),  (0.040, 0.12, 0.024), mat_dark, bevel=0.005)
add_box(root, "Grip",       (0.0, -0.20, -0.075), (0.034, 0.052, 0.125), mat_olive, rot=(-0.28, 0, 0), bevel=0.005)
add_box(root, "Mag",        (0.0, 0.03, -0.070),  (0.036, 0.095, 0.088), mat_dark, bevel=0.003)

# Ferrolho lateral (Bolt handle)
add_cyl(root, "BoltBody",   (0.0, -0.10, 0.032),   0.012, 0.18, mat_steel)
add_box(root, "BoltStem",   (0.028, -0.14, 0.028), (0.040, 0.012, 0.012), mat_steel, rot=(0, 0.3, 0), bevel=0.002)
bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=10, radius=0.012, location=(0.048, -0.14, 0.018))
knob = bpy.context.active_object; knob.name = "BoltKnob"; knob.data.materials.append(mat_dark); knob.parent = root

# Cano longo + Supressor estriado + Bipé dobrado
add_cyl(root, "Barrel",     (0.0, 0.56, 0.018),  0.015, 0.78, mat_dark, verts=20)
add_cyl(root, "Suppressor", (0.0, 0.96, 0.018),  0.025, 0.19, mat_dark, verts=20)
for i in range(4):
    add_cyl(root, f"SuppRing_{i}", (0.0, 0.90 + i * 0.04, 0.018), 0.027, 0.010, mat_steel, verts=20)
add_box(root, "BipodMount", (0.0, 0.38, -0.038), (0.038, 0.045, 0.024), mat_dark, bevel=0.002)
add_cyl(root, "BipodLegL",  (-0.028, 0.25, -0.048), 0.006, 0.24, mat_dark, verts=10)
add_cyl(root, "BipodLegR",  ( 0.028, 0.25, -0.048), 0.006, 0.24, mat_dark, verts=10)

# Luneta tática com torres de ajuste
add_box(root, "ScopeRail",  (0.0, 0.01, 0.044),  (0.026, 0.26, 0.012), mat_dark, bevel=0.001)
add_box(root, "Mount_R",    (0.0, -0.08, 0.066), (0.028, 0.026, 0.038), mat_dark, bevel=0.002)
add_box(root, "Mount_F",    (0.0, 0.10, 0.066),  (0.028, 0.026, 0.038), mat_dark, bevel=0.002)
add_cyl(root, "ScopeTube",  (0.0, 0.01, 0.095),  0.024, 0.32, mat_dark, verts=24)
add_cyl(root, "ScopeEye",   (0.0, -0.16, 0.095), 0.030, 0.065, mat_dark, verts=24)
add_cyl(root, "ScopeFront", (0.0, 0.18, 0.095),  0.034, 0.085, mat_dark, verts=24)
add_cyl(root, "ScopeLens",  (0.0, 0.222, 0.095), 0.029, 0.008, mat_lens, verts=24)
add_cyl(root, "TurretTop",  (0.0, 0.01, 0.125),  0.012, 0.028, mat_dark, rot=(0, 0, 0), verts=14)
add_cyl(root, "TurretSide", (0.030, 0.01, 0.095),0.012, 0.024, mat_dark, rot=(0, math.radians(90), 0), verts=14)

add_recoil_anim(root, back=-0.09, up=0.022, rot_x=0.20)
bpy.ops.export_scene.gltf(filepath=os.path.abspath("assets/models/sniper.glb"), export_format='GLB', export_animations=True, export_yup=True)

# ==========================================================
# 3. PISTOLA TÁTICA (pistol.glb)
# ==========================================================
reset_scene()
mat_slide = make_mat("P_Slide", (0.18, 0.20, 0.23), metallic=0.92, roughness=0.24)
mat_frame = make_mat("P_Frame", (0.08, 0.08, 0.09), metallic=0.15, roughness=0.62)
mat_steel = make_mat("P_Steel", (0.65, 0.67, 0.70), metallic=0.95, roughness=0.20)
mat_glow  = make_mat("P_Glow",  (0.15, 1.0,  0.35), emission=(0.15, 1.0, 0.35), emission_strength=4.5)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
root = bpy.context.active_object
root.name = "Pistol_Root"

add_box(root, "Frame",      (0.0, 0.02, -0.008), (0.032, 0.19, 0.026), mat_frame, bevel=0.003)
add_box(root, "Slide",      (0.0, 0.02, 0.020),  (0.030, 0.195, 0.034), mat_slide, bevel=0.004)
# Ranhuras do ferrolho
for i in range(5):
    add_box(root, f"Serr_{i}", (0.0, -0.055 + i * 0.010, 0.020), (0.032, 0.004, 0.028), mat_frame, bevel=0.0005)
add_cyl(root, "Barrel",     (0.0, 0.125, 0.022), 0.009, 0.06, mat_steel, verts=16)
add_box(root, "Grip",       (0.0, -0.055, -0.075), (0.029, 0.054, 0.125), mat_frame, rot=(-0.26, 0, 0), bevel=0.005)
add_box(root, "MagBase",    (0.0, -0.075, -0.138), (0.032, 0.060, 0.016), mat_slide, rot=(-0.26, 0, 0), bevel=0.002)
add_box(root, "TrigGuard",  (0.0, 0.015, -0.036),  (0.016, 0.060, 0.006), mat_frame, bevel=0.001)
add_box(root, "Trigger",    (0.0, 0.002, -0.024),  (0.007, 0.010, 0.022), mat_steel, rot=(-0.2, 0, 0), bevel=0.001)
# Lanterna tática no trilho inferior
add_box(root, "TacLight",   (0.0, 0.085, -0.032),  (0.026, 0.058, 0.024), mat_slide, bevel=0.003)
add_cyl(root, "TacLens",    (0.0, 0.116, -0.032),  0.010, 0.006, mat_steel, verts=12)
# Mira de 3 pontos luminosos (trítio)
add_box(root, "SightF",     (0.0, 0.102, 0.041),    (0.008, 0.012, 0.010), mat_slide, bevel=0.001)
add_box(root, "SightR",     (0.0, -0.060, 0.041),   (0.022, 0.012, 0.010), mat_slide, bevel=0.001)
bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=6, radius=0.0022, location=(0.0, 0.095, 0.042))
d1 = bpy.context.active_object; d1.name = "GlowF"; d1.data.materials.append(mat_glow); d1.parent = root
bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=6, radius=0.0020, location=(-0.007, -0.066, 0.042))
d2 = bpy.context.active_object; d2.name = "GlowRL"; d2.data.materials.append(mat_glow); d2.parent = root
bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=6, radius=0.0020, location=( 0.007, -0.066, 0.042))
d3 = bpy.context.active_object; d3.name = "GlowRR"; d3.data.materials.append(mat_glow); d3.parent = root

add_recoil_anim(root, back=-0.045, up=0.016, rot_x=0.18)
bpy.ops.export_scene.gltf(filepath=os.path.abspath("assets/models/pistol.glb"), export_format='GLB', export_animations=True, export_yup=True)

# ==========================================================
# 4. FACA TÁTICA (knife.glb)
# ==========================================================
reset_scene()
mat_blade  = make_mat("K_Blade",  (0.76, 0.80, 0.85), metallic=0.97, roughness=0.14)
mat_edge   = make_mat("K_Edge",   (0.92, 0.94, 0.96), metallic=0.98, roughness=0.08)
mat_handle = make_mat("K_Handle", (0.10, 0.10, 0.11), metallic=0.12, roughness=0.68)
mat_ring   = make_mat("K_Ring",   (0.22, 0.24, 0.26), metallic=0.88, roughness=0.28)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
root = bpy.context.active_object
root.name = "Knife_Root"

# Cabo ergonômico com sulcos
add_box(root, "Handle_Core", (0.0, -0.085, 0.0), (0.022, 0.135, 0.032), mat_handle, bevel=0.006, segs=3)
for i in range(4):
    add_box(root, f"GripRib_{i}", (0.0, -0.125 + i * 0.026, -0.016), (0.024, 0.012, 0.008), mat_ring, bevel=0.002)
# Guarda dupla
add_box(root, "Guard", (0.0, -0.012, 0.0), (0.028, 0.016, 0.058), mat_ring, bevel=0.003)
# Lâmina principal + fio brilhante + ponta chanfrada
add_box(root, "Blade_Body", (0.0, 0.090, 0.004), (0.008, 0.190, 0.034), mat_blade, bevel=0.002)
add_box(root, "Blade_Edge", (0.0, 0.090, -0.013),(0.003, 0.186, 0.010), mat_edge, bevel=0.001)
add_box(root, "Blade_Tip",  (0.0, 0.192, -0.001),(0.006, 0.050, 0.026), mat_blade, rot=(0.45, 0, 0), bevel=0.0015)
# Anel tático no pomo
bpy.ops.mesh.primitive_torus_add(major_radius=0.020, minor_radius=0.005, location=(0.0, -0.172, 0.0), rotation=(0, math.radians(90), 0))
ring = bpy.context.active_object; ring.name = "PommelRing"; ring.data.materials.append(mat_ring); ring.parent = root

# Animação de corte
root.location = (0, 0, 0); root.rotation_euler = (0, 0, 0)
root.keyframe_insert(data_path="location", frame=1); root.keyframe_insert(data_path="rotation_euler", frame=1)
root.location = (-0.09, 0.09, -0.02); root.rotation_euler = (-0.35, 0.45, -0.45)
root.keyframe_insert(data_path="location", frame=4); root.keyframe_insert(data_path="rotation_euler", frame=4)
root.location = (0, 0, 0); root.rotation_euler = (0, 0, 0)
root.keyframe_insert(data_path="location", frame=15); root.keyframe_insert(data_path="rotation_euler", frame=15)

bpy.ops.export_scene.gltf(filepath=os.path.abspath("assets/models/knife.glb"), export_format='GLB', export_animations=True, export_yup=True)
print("Todas as 4 armas PRO exportadas com sucesso!")