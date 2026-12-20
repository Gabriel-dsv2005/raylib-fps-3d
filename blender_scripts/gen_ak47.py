import bpy, os, math

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 15

def make_mat(name, color, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

mat_metal_dark = make_mat("MetalEscuro", (0.11, 0.12, 0.13), metallic=0.88, roughness=0.32)
mat_metal_bolt = make_mat("Ferrolho",    (0.45, 0.46, 0.48), metallic=0.92, roughness=0.25)
mat_wood       = make_mat("MadeiraAK",   (0.46, 0.21, 0.08), metallic=0.0,  roughness=0.48)
mat_mag        = make_mat("Carregador",  (0.08, 0.08, 0.09), metallic=0.55, roughness=0.42)
mat_bakelite   = make_mat("Grip",        (0.28, 0.12, 0.06), metallic=0.0,  roughness=0.40)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
root = bpy.context.active_object
root.name = "AK47_Root"

def apply_bevel(obj, width=0.004, segments=2):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)

def add_box(name, loc, scale, mat, rot=(0, 0, 0), bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        apply_bevel(obj, width=bevel, segments=2)
    obj.data.materials.append(mat)
    obj.parent = root
    return obj

def add_cyl(name, loc, radius, depth, mat, rot=(math.radians(90), 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    obj.parent = root
    return obj

# --- RECEIVER (Corpo principal) ---
add_box("Receiver_Base",  (0.0, -0.02, 0.0),    (0.044, 0.30, 0.062), mat_metal_dark, bevel=0.004)
add_box("DustCover",      (0.0, -0.04, 0.036),  (0.040, 0.25, 0.024), mat_metal_dark, bevel=0.008)
add_box("BoltCarrier",    (0.024, 0.03, 0.018), (0.010, 0.11, 0.022), mat_metal_bolt, bevel=0.002)
add_box("ChargingHandle", (0.038, 0.06, 0.018), (0.026, 0.012, 0.012), mat_metal_bolt, bevel=0.002)

# --- GUARDA-MÃƒO (Madeira inferior e superior) ---
add_box("Handguard_Lower", (0.0, 0.22, -0.004), (0.048, 0.19, 0.044), mat_wood, bevel=0.006)
add_box("Handguard_Upper", (0.0, 0.22,  0.036), (0.040, 0.16, 0.028), mat_wood, bevel=0.007)
add_box("Handguard_BandF", (0.0, 0.315, 0.012), (0.046, 0.016, 0.060), mat_metal_dark, bevel=0.002)

# --- CANO E SISTEMA DE GÃS (Cilindros reais) ---
add_cyl("Barrel",        (0.0, 0.44, 0.008), 0.011, 0.46, mat_metal_dark)
add_cyl("CleaningRod",   (0.0, 0.42, -0.016), 0.004, 0.38, mat_metal_dark)
add_cyl("GasTube",       (0.0, 0.34, 0.040), 0.010, 0.16, mat_metal_dark)
add_box("GasBlock",      (0.0, 0.42, 0.025), (0.026, 0.035, 0.056), mat_metal_dark, bevel=0.003)
add_cyl("MuzzleBrake",   (0.0, 0.67, 0.008), 0.014, 0.048, mat_metal_dark, verts=12)

# --- MIRA TRASEIRA E FRONTAL ---
add_box("RearSightBase", (0.0, 0.12, 0.048), (0.030, 0.065, 0.020), mat_metal_dark, bevel=0.002)
add_box("FrontSightBase",(0.0, 0.59, 0.030), (0.022, 0.030, 0.060), mat_metal_dark, bevel=0.002)
add_box("FrontSightEarL",(-0.010, 0.59, 0.066), (0.004, 0.016, 0.026), mat_metal_dark, bevel=0.001)
add_box("FrontSightEarR",( 0.010, 0.59, 0.066), (0.004, 0.016, 0.026), mat_metal_dark, bevel=0.001)
add_cyl("FrontSightPost",(0.0, 0.59, 0.064), 0.0025, 0.022, mat_metal_bolt, rot=(0, 0, 0), verts=8)

# --- CORONHA DE MADEIRA ---
add_box("Stock_Main",    (0.0, -0.31, -0.020), (0.038, 0.28, 0.062), mat_wood, rot=(0.14, 0, 0), bevel=0.006)
add_box("Stock_Lower",   (0.0, -0.33, -0.055), (0.036, 0.24, 0.038), mat_wood, rot=(0.22, 0, 0), bevel=0.005)
add_box("Stock_Butt",    (0.0, -0.45, -0.048), (0.040, 0.016, 0.115), mat_metal_dark, rot=(0.08, 0, 0), bevel=0.003)

# --- EMPUNHADURA E GATILHO ---
add_box("Grip",          (0.0, -0.11, -0.082), (0.030, 0.050, 0.125), mat_bakelite, rot=(-0.36, 0, 0), bevel=0.005)
add_box("TriggerGuard",  (0.0, -0.045, -0.048), (0.018, 0.075, 0.006), mat_metal_dark, bevel=0.001)
add_box("Trigger",       (0.0, -0.055, -0.036), (0.006, 0.010, 0.026), mat_metal_bolt, rot=(-0.2, 0, 0), bevel=0.001)

# --- CARREGADOR BANANA CURVADO (5 segmentos suaves) ---
mag_segments = 5
for i in range(mag_segments):
    t = i / (mag_segments - 1)
    y = 0.055 + (t * t) * 0.085
    z = -0.048 - t * 0.185
    rot_x = 0.14 + t * 0.42
    add_box(f"Mag_{i}", (0.0, y, z), (0.030, 0.058, 0.060), mat_mag, rot=(rot_x, 0, 0), bevel=0.003)

# --- ANIMAÃ‡ÃƒO DE RECUO (Fire) ---
root.location = (0, 0, 0)
root.rotation_euler = (0, 0, 0)
root.keyframe_insert(data_path="location", frame=1)
root.keyframe_insert(data_path="rotation_euler", frame=1)

root.location = (0, -0.05, 0.012)
root.rotation_euler = (0.12, 0, 0)
root.keyframe_insert(data_path="location", frame=3)
root.keyframe_insert(data_path="rotation_euler", frame=3)

root.location = (0, 0, 0)
root.rotation_euler = (0, 0, 0)
root.keyframe_insert(data_path="location", frame=15)
root.keyframe_insert(data_path="rotation_euler", frame=15)

out_path = os.path.abspath(r"assets/models/ak47.glb")
bpy.ops.export_scene.gltf(
    filepath=out_path,
    export_format='GLB',
    export_animations=True,
    export_yup=True
)
print("AK-47 detalhada exportada:", out_path)