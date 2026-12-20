import bpy, os

bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, color, roughness=0.7):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

mat_ground = make_mat("Chao", (0.18, 0.38, 0.20), 0.9)
mat_wall   = make_mat("Muro", (0.45, 0.45, 0.48), 0.85)
mat_crate  = make_mat("Caixa", (0.55, 0.36, 0.18), 0.8)
mat_accent = make_mat("Destaque", (0.75, 0.25, 0.18), 0.6)

def add_box(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    return obj

# Chão
add_box("Floor", (0, 0, -0.25), (32, 32, 0.5), mat_ground)

# Muros externos
add_box("Wall_N", (0, 15.5, 1.5), (32, 1, 3), mat_wall)
add_box("Wall_S", (0, -15.5, 1.5), (32, 1, 3), mat_wall)
add_box("Wall_E", (15.5, 0, 1.5), (1, 32, 3), mat_wall)
add_box("Wall_W", (-15.5, 0, 1.5), (1, 32, 3), mat_wall)

# Coberturas / Caixas táticas
add_box("Crate_1", (-4, 3, 0.75), (2.2, 2.2, 1.5), mat_crate)
add_box("Crate_2", (5, -2, 0.75), (2.5, 2.5, 1.5), mat_crate)
add_box("Crate_3", (0, -6, 1.0), (4.0, 1.5, 2.0), mat_accent)
add_box("Pillar_1", (-6, -6, 2.5), (1.5, 1.5, 5.0), mat_wall)
add_box("Pillar_2", (6, 6, 2.5), (1.5, 1.5, 5.0), mat_wall)

out_path = os.path.abspath(r"assets/models/mapa.glb")
bpy.ops.export_scene.gltf(filepath=out_path, export_format='GLB', export_apply=True)
print("Mapa exportado:", out_path)