import bpy, os, math

def reset_scene():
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

def add_box(root, name, loc, scale, mat, rot=(0, 0, 0), bevel=0.003):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new(name="Bevel", type='BEVEL')
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = 'ANGLE'
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.materials.append(mat)
    obj.parent = root
    return obj

def add_cyl(root, name, loc, radius, depth, mat, rot=(math.radians(90), 0, 0), verts=16):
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

# 1. SNIPER (sniper.glb)
reset_scene()
mat_olive = make_mat("Olive", (0.22, 0.28, 0.20), 0.1, 0.65)
mat_metal = make_mat("Metal", (0.10, 0.11, 0.12), 0.9, 0.3)
mat_lens  = make_mat("Lens",  (0.15, 0.65, 0.95), 0.2, 0.05)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
root = bpy.context.active_object
root.name = "Sniper_Root"

add_box(root, "Body",      (0, -0.05, 0.0),   (0.05, 0.50, 0.075), mat_olive, bevel=0.005)
add_box(root, "Stock",     (0, -0.42, -0.02), (0.046, 0.30, 0.095), mat_olive, bevel=0.006)
add_cyl(root, "Barrel",    (0, 0.52, 0.015),  0.014, 0.72, mat_metal)
add_cyl(root, "Suppressor",(0, 0.92, 0.015),  0.022, 0.16, mat_metal)
add_box(root, "Mag",       (0, 0.02, -0.07),  (0.036, 0.09, 0.08), mat_metal, bevel=0.003)
add_box(root, "Grip",      (0, -0.18, -0.08), (0.032, 0.05, 0.12), mat_olive, rot=(-0.3, 0, 0), bevel=0.004)
# Luneta (Scope)
add_box(root, "Mount1",    (0, -0.08, 0.055), (0.022, 0.025, 0.04), mat_metal, bevel=0.002)
add_box(root, "Mount2",    (0, 0.10, 0.055),  (0.022, 0.025, 0.04), mat_metal, bevel=0.002)
add_cyl(root, "ScopeTube", (0, 0.01, 0.085),  0.024, 0.30, mat_metal)
add_cyl(root, "ScopeFront",(0, 0.17, 0.085),  0.031, 0.06, mat_metal)
add_cyl(root, "Lens",      (0, 0.20, 0.085),  0.026, 0.01, mat_lens)
add_recoil_anim(root, back=-0.09, up=0.02, rot_x=0.20)

bpy.ops.export_scene.gltf(filepath=os.path.abspath("assets/models/sniper.glb"), export_format='GLB', export_animations=True, export_yup=True)

# 2. PISTOLA (pistol.glb)
reset_scene()
mat_slide = make_mat("Slide", (0.16, 0.17, 0.19), 0.9, 0.28)
mat_frame = make_mat("Frame", (0.09, 0.09, 0.10), 0.2, 0.65)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
root = bpy.context.active_object
root.name = "Pistol_Root"

add_box(root, "Frame",   (0, 0.02, -0.01), (0.030, 0.18, 0.026), mat_frame, bevel=0.003)
add_box(root, "Slide",   (0, 0.02, 0.018), (0.029, 0.185, 0.032), mat_slide, bevel=0.004)
add_cyl(root, "Barrel",  (0, 0.12, 0.020), 0.009, 0.06, mat_slide)
add_box(root, "Grip",    (0, -0.05, -0.075), (0.028, 0.052, 0.12), mat_frame, rot=(-0.28, 0, 0), bevel=0.004)
add_box(root, "SightF",  (0, 0.095, 0.038), (0.008, 0.012, 0.010), mat_slide, bevel=0.001)
add_box(root, "SightR",  (0, -0.055, 0.038), (0.020, 0.012, 0.010), mat_slide, bevel=0.001)
add_recoil_anim(root, back=-0.04, up=0.015, rot_x=0.18)

bpy.ops.export_scene.gltf(filepath=os.path.abspath("assets/models/pistol.glb"), export_format='GLB', export_animations=True, export_yup=True)

# 3. FACA (knife.glb)
reset_scene()
mat_blade  = make_mat("Blade",  (0.75, 0.78, 0.82), 0.96, 0.18)
mat_handle = make_mat("Handle", (0.12, 0.10, 0.09), 0.1,  0.7)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
root = bpy.context.active_object
root.name = "Knife_Root"

add_box(root, "Handle", (0, -0.09, 0.0), (0.022, 0.14, 0.030), mat_handle, bevel=0.004)
add_box(root, "Guard",  (0, -0.015, 0.0), (0.026, 0.015, 0.052), mat_blade, bevel=0.002)
add_box(root, "Blade",  (0, 0.10, 0.0), (0.006, 0.21, 0.034), mat_blade, bevel=0.0015)

# Animação de corte
root.location = (0, 0, 0)
root.rotation_euler = (0, 0, 0)
root.keyframe_insert(data_path="location", frame=1)
root.keyframe_insert(data_path="rotation_euler", frame=1)

root.location = (-0.08, 0.08, -0.02)
root.rotation_euler = (-0.35, 0.45, -0.45)
root.keyframe_insert(data_path="location", frame=4)
root.keyframe_insert(data_path="rotation_euler", frame=4)

root.location = (0, 0, 0)
root.rotation_euler = (0, 0, 0)
root.keyframe_insert(data_path="location", frame=15)
root.keyframe_insert(data_path="rotation_euler", frame=15)

bpy.ops.export_scene.gltf(filepath=os.path.abspath("assets/models/knife.glb"), export_format='GLB', export_animations=True, export_yup=True)
print("Arsenal exportado com sucesso!")