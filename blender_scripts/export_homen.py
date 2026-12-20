import bpy, os, math

arm = bpy.data.objects.get("Armature")
if not arm or arm.type != 'ARMATURE':
    print("ERRO: Armature não encontrada no homen.blend!")
    raise SystemExit(1)

bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')

arm.animation_data_create()

def make_action(name, end_frame, pose_fn):
    action = bpy.data.actions.new(name=name)
    arm.animation_data.action = action
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = end_frame

    for bone in arm.pose.bones:
        bone.rotation_mode = 'XYZ'
        bone.rotation_euler = (0, 0, 0)

    def rot(bone_name, frame, rx=0.0, ry=0.0, rz=0.0):
        b = arm.pose.bones.get(bone_name)
        if not b:
            return
        b.rotation_mode = 'XYZ'
        b.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        b.keyframe_insert(data_path="rotation_euler", frame=frame)

    pose_fn(rot)

    # Empurra a Action para uma NLA Track para exportar todas no .glb
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, 1, action)
    strip.name = name
    arm.animation_data.action = None

def base_arms(rot, frame, swing_l=0.0, swing_r=0.0):
    rot("mixamorig:LeftArm", frame, rx=swing_l, rz=-68)
    rot("mixamorig:RightArm", frame, rx=swing_r, rz=68)
    rot("mixamorig:LeftForeArm", frame, rx=-15, ry=15)
    rot("mixamorig:RightForeArm", frame, rx=-15, ry=-15)

# 0. Idle
def pose_idle(rot):
    for f, b in [(1, 0.0), (15, 4.0), (30, 0.0)]:
        rot("mixamorig:Spine", f, rx=b)
        rot("mixamorig:Head", f, rx=-b * 0.5)
        base_arms(rot, f, 0, 0)

# 1. Walk (andar para frente)
def pose_walk(rot):
    for f, a in [(1, 28), (15, -28), (30, 28)]:
        rot("mixamorig:LeftUpLeg",  f, rx=a)
        rot("mixamorig:RightUpLeg", f, rx=-a)
        rot("mixamorig:LeftLeg",    f, rx=max(0, -a * 0.8))
        rot("mixamorig:RightLeg",   f, rx=max(0,  a * 0.8))
        rot("mixamorig:Spine",      f, rx=6)
        base_arms(rot, f, -a * 0.65, a * 0.65)

# 2. Run (correr para frente)
def pose_run(rot):
    for f, a in [(1, 48), (10, -48), (20, 48)]:
        rot("mixamorig:LeftUpLeg",  f, rx=a)
        rot("mixamorig:RightUpLeg", f, rx=-a)
        rot("mixamorig:LeftLeg",    f, rx=max(0, -a * 1.1))
        rot("mixamorig:RightLeg",   f, rx=max(0,  a * 1.1))
        rot("mixamorig:Spine",      f, rx=16)
        base_arms(rot, f, -a * 0.9, a * 0.9)

# 3. StrafeLeft (andar/correr para a esquerda)
def pose_strafe_left(rot):
    for f, s in [(1, 22), (12, -22), (24, 22)]:
        rot("mixamorig:LeftUpLeg",  f, rz=-s)
        rot("mixamorig:RightUpLeg", f, rz=s)
        rot("mixamorig:Spine",      f, rz=-6, rx=6)
        base_arms(rot, f, -10, 10)

# 4. StrafeRight (andar/correr para a direita)
def pose_strafe_right(rot):
    for f, s in [(1, -22), (12, 22), (24, -22)]:
        rot("mixamorig:LeftUpLeg",  f, rz=-s)
        rot("mixamorig:RightUpLeg", f, rz=s)
        rot("mixamorig:Spine",      f, rz=6, rx=6)
        base_arms(rot, f, 10, -10)

# 5. WalkBack (andar para trás)
def pose_walk_back(rot):
    for f, a in [(1, -24), (15, 24), (30, -24)]:
        rot("mixamorig:LeftUpLeg",  f, rx=a)
        rot("mixamorig:RightUpLeg", f, rx=-a)
        rot("mixamorig:LeftLeg",    f, rx=max(0, a * 0.7))
        rot("mixamorig:RightLeg",   f, rx=max(0, -a * 0.7))
        rot("mixamorig:Spine",      f, rx=-5)
        base_arms(rot, f, a * 0.5, -a * 0.5)

make_action("Idle",        30, pose_idle)
make_action("Walk",        30, pose_walk)
make_action("Run",         20, pose_run)
make_action("StrafeLeft",  24, pose_strafe_left)
make_action("StrafeRight", 24, pose_strafe_right)
make_action("WalkBack",    30, pose_walk_back)

bpy.ops.object.mode_set(mode='OBJECT')

out_path = os.path.abspath(r"assets/models/homen.glb")
bpy.ops.export_scene.gltf(
    filepath=out_path,
    export_format='GLB',
    export_animations=True,
    export_nla_strips=True,
    export_yup=True
)
print("homen.glb exportado com 6 animações:", out_path)