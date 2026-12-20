import bpy, os, math
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
fbx_path = r"C:\Users\gabrd\Downloads\T-Pose.fbx"
bpy.ops.import_scene.fbx(filepath=fbx_path)

arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
if not arm:
    raise SystemExit("Armature nao encontrada!")

# Limpa acoes antigas do T-Pose
for act in list(bpy.data.actions):
    bpy.data.actions.remove(act)
if arm.animation_data:
    arm.animation_data_clear()

# Aplica rotacao e escala para deixar a malha e o esqueleto em metros (Z-up)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

bones = arm.data.bones
PREFIX = "mixamorig1:"

def bhead(name):
    return bones[PREFIX + name].head_local.copy()

def bdir(name, child_name=None):
    if child_name and (PREFIX + child_name) in bones:
        v = bhead(child_name) - bhead(name)
    else:
        b = bones[PREFIX + name]
        v = b.tail_local - b.head_local
    return v.normalized()

# Calcula os eixos anatomicos REAIS do personagem no espaco da Armature
p_hips = bhead("Hips")
p_head = bhead("Head")
p_larm = bhead("LeftArm")
p_rarm = bhead("RightArm")

UP = (p_head - p_hips).normalized()
LEFT = p_larm - p_rarm
LEFT = (LEFT - LEFT.dot(UP) * UP).normalized()
RIGHT = -LEFT
FORWARD = LEFT.cross(UP).normalized()

torso_len = (p_head - p_hips).length
bob_scale = torso_len / 0.75

print(f"Eixos detectados -> UP:{tuple(round(c,3) for c in UP)} LEFT:{tuple(round(c,3) for c in LEFT)} FWD:{tuple(round(c,3) for c in FORWARD)} torso:{torso_len:.3f}m")

def R(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)

# Rotacoes exatas para baixar os bracos da T-Pose ate ao lado do corpo (leve folga de ~8 graus)
target_arm_l = (-UP + 0.14 * LEFT).normalized()
target_arm_r = (-UP + 0.14 * RIGHT).normalized()

R_down_l_arm  = bdir("LeftArm", "LeftForeArm").rotation_difference(target_arm_l).to_matrix()
R_down_r_arm  = bdir("RightArm", "RightForeArm").rotation_difference(target_arm_r).to_matrix()
R_down_l_fore = bdir("LeftForeArm", "LeftHand").rotation_difference(target_arm_l).to_matrix()
R_down_r_fore = bdir("RightForeArm", "RightHand").rotation_difference(target_arm_r).to_matrix()

# Ordem topologica (pai sempre antes de filho)
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')

scene = bpy.context.scene
scene.render.fps = 30
arm.animation_data_create()

def make_action(name, num_frames, sample_step, pose_fn):
    action = bpy.data.actions.new(name=name)
    arm.animation_data.action = action
    scene.frame_start = 1
    scene.frame_end = num_frames + 1

    # Zera todas as poses iniciais
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)

    last_quats = {}

    frames = list(range(1, num_frames + 1, sample_step))
    if frames[-1] != num_frames + 1:
        frames.append(num_frames + 1)

    for f in frames:
        # phase fecha exatamente em 2*pi no ultimo frame (loop perfeito)
        phase = 2.0 * math.pi * ((f - 1) / float(num_frames))
        R_pose_cur = {}

        def set_bone(short_name, R_delta, loc_world=None):
            full = PREFIX + short_name
            pb = arm.pose.bones.get(full)
            if not pb:
                return
            b = pb.bone
            R_rest = b.matrix_local.to_3x3()
            R_desired = R_delta @ R_rest

            if b.parent and b.parent.name in R_pose_cur:
                P_rest = b.parent.matrix_local.to_3x3()
                P_pose = R_pose_cur[b.parent.name]
                R_basis = R_rest.inverted() @ P_rest @ P_pose.inverted() @ R_desired
            else:
                R_basis = R_rest.inverted() @ R_desired

            q = R_basis.to_quaternion()
            # Evita flip de 360 graus entre keyframes
            if full in last_quats and last_quats[full].dot(q) < 0.0:
                q.negate()
            last_quats[full] = q.copy()

            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = q
            pb.keyframe_insert(data_path="rotation_quaternion", frame=f)

            if loc_world is not None:
                pb.location = R_rest.inverted() @ loc_world
                pb.keyframe_insert(data_path="location", frame=f)

            R_pose_cur[full] = R_desired

        p = pose_fn(phase)

        # Desmembra parametros de pose
        bob         = p.get("bob", 0.0) * bob_scale
        hips_yaw    = p.get("hips_yaw", 0.0)
        hips_pitch  = p.get("hips_pitch", 0.0)
        hips_roll   = p.get("hips_roll", 0.0)

        spine_yaw   = p.get("spine_yaw", 0.0)
        spine_pitch = p.get("spine_pitch", 0.0)
        spine_roll  = p.get("spine_roll", 0.0)

        head_pitch  = p.get("head_pitch", -spine_pitch * 0.75)
        head_yaw    = p.get("head_yaw", -(hips_yaw + spine_yaw) * 0.85)

        hip_l       = p.get("hip_l", 0.0)
        hip_r       = p.get("hip_r", 0.0)
        knee_l      = p.get("knee_l", 0.0)
        knee_r      = p.get("knee_r", 0.0)
        abd_l       = max(0.0, p.get("abd_l", 0.0))  # >= 0: abre para fora, nunca cruza!
        abd_r       = max(0.0, p.get("abd_r", 0.0))  # >= 0: abre para fora, nunca cruza!
        foot_l      = p.get("foot_l", 0.0)
        foot_r      = p.get("foot_r", 0.0)

        swing_l     = p.get("swing_l", 0.0)
        swing_r     = p.get("swing_r", 0.0)
        elbow_l     = p.get("elbow_l", 16.0)
        elbow_r     = p.get("elbow_r", 16.0)
        arm_out_l   = p.get("arm_out_l", 0.0)
        arm_out_r   = p.get("arm_out_r", 0.0)

        # --- Quadril e Coluna (pai -> filho) ---
        R_hips = R(UP, hips_yaw) @ R(LEFT, hips_pitch) @ R(FORWARD, hips_roll)
        set_bone("Hips", R_hips, loc_world=UP * bob)

        def torso_rot(frac):
            return (
                R(UP, hips_yaw + spine_yaw * frac)
                @ R(LEFT, hips_pitch + (spine_pitch - hips_pitch) * frac)
                @ R(FORWARD, hips_roll + (spine_roll - hips_roll) * frac)
            )

        R_s0 = torso_rot(0.35)
        R_s1 = torso_rot(0.70)
        R_s2 = torso_rot(1.00)
        set_bone("Spine",  R_s0)
        set_bone("Spine1", R_s1)
        set_bone("Spine2", R_s2)

        R_neck = R(UP, hips_yaw + spine_yaw + head_yaw * 0.45) @ R(LEFT, spine_pitch + head_pitch * 0.45)
        R_head = R(UP, hips_yaw + spine_yaw + head_yaw)        @ R(LEFT, spine_pitch + head_pitch)
        set_bone("Neck", R_neck)
        set_bone("Head", R_head)

        # --- Bracos (seguem o tronco, descem ao lado do corpo e dobram o cotovelo para frente) ---
        set_bone("LeftShoulder",  R_s2)
        set_bone("RightShoulder", R_s2)

        R_arm_l  = R_s2 @ R(FORWARD,  arm_out_l) @ R(RIGHT, swing_l)           @ R_down_l_arm
        R_fore_l = R_s2 @ R(FORWARD,  arm_out_l) @ R(RIGHT, swing_l + elbow_l) @ R_down_l_fore
        R_arm_r  = R_s2 @ R(FORWARD, -arm_out_r) @ R(RIGHT, swing_r)           @ R_down_r_arm
        R_fore_r = R_s2 @ R(FORWARD, -arm_out_r) @ R(RIGHT, swing_r + elbow_r) @ R_down_r_fore

        set_bone("LeftArm",      R_arm_l)
        set_bone("LeftForeArm",  R_fore_l)
        set_bone("LeftHand",     R_fore_l)

        set_bone("RightArm",     R_arm_r)
        set_bone("RightForeArm", R_fore_r)
        set_bone("RightHand",    R_fore_r)

        # --- Pernas (hip > 0 = frente, knee > 0 = dobra para tras, abd >= 0 = abre para fora) ---
        R_hip_rot = R(UP, hips_yaw)
        set_bone("LeftUpLeg",  R_hip_rot @ R(FORWARD,  abd_l) @ R(RIGHT, hip_l))
        set_bone("LeftLeg",    R_hip_rot @ R(FORWARD,  abd_l) @ R(RIGHT, hip_l - knee_l))
        set_bone("LeftFoot",   R_hip_rot @ R(RIGHT, foot_l))

        set_bone("RightUpLeg", R_hip_rot @ R(FORWARD, -abd_r) @ R(RIGHT, hip_r))
        set_bone("RightLeg",   R_hip_rot @ R(FORWARD, -abd_r) @ R(RIGHT, hip_r - knee_r))
        set_bone("RightFoot",  R_hip_rot @ R(RIGHT, foot_r))

    # Empurra para NLA Track (1 faixa por animacao)
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, 1, action)
    strip.name = name
    arm.animation_data.action = None

# 1. Idle (60 frames = 2.0s, respiracao relaxada, bracos caidos naturalmente)
def anim_idle(ph):
    s = math.sin(ph)
    return dict(
        bob=0.008 * s,
        spine_pitch=2.0 + 1.5 * s,
        hip_l=1.5, hip_r=1.5,
        knee_l=4.0, knee_r=4.0,
        swing_l=3.0 + 1.0 * s, swing_r=3.0 + 1.0 * s,
        elbow_l=16.0 + 2.0 * s, elbow_r=16.0 + 2.0 * s,
        arm_out_l=2.0, arm_out_r=2.0,
    )

# 2. Walk (30 frames = 1.0s, passada humana natural em oposicao braco/perna)
def anim_walk(ph):
    s = math.sin(ph)
    kl = max(0.0, math.cos(ph + 0.15))
    kr = max(0.0, math.cos(ph + math.pi + 0.15))
    return dict(
        bob=0.025 * math.cos(2.0 * ph),
        hips_yaw=-6.0 * s,
        hips_pitch=2.0,
        spine_yaw=7.5 * s,
        spine_pitch=4.5,
        hip_l=26.0 * s,
        hip_r=-26.0 * s,
        knee_l=4.0 + 38.0 * kl,
        knee_r=4.0 + 38.0 * kr,
        foot_l=10.0 * s,
        foot_r=-10.0 * s,
        swing_l=-24.0 * s,
        swing_r=24.0 * s,
        elbow_l=18.0 + 18.0 * max(0.0, -s),
        elbow_r=18.0 + 18.0 * max(0.0,  s),
        arm_out_l=3.0, arm_out_r=3.0,
    )

# 3. Run (20 frames = 0.67s, tronco inclinado, cotovelos ~82 graus, zero bracos pro alto)
def anim_run(ph):
    s = math.sin(ph)
    kl = max(0.0, math.cos(ph + 0.25))
    kr = max(0.0, math.cos(ph + math.pi + 0.25))
    return dict(
        bob=-0.015 + 0.045 * math.cos(2.0 * ph),
        hips_yaw=-10.0 * s,
        hips_pitch=7.0,
        spine_yaw=12.0 * s,
        spine_pitch=16.0,
        hip_l=42.0 * s + 6.0,
        hip_r=-42.0 * s + 6.0,
        knee_l=8.0 + 72.0 * kl,
        knee_r=8.0 + 72.0 * kr,
        foot_l=12.0 * s - 8.0,
        foot_r=-12.0 * s - 8.0,
        swing_l=-36.0 * s + 8.0,
        swing_r=36.0 * s + 8.0,
        elbow_l=78.0 + 12.0 * max(0.0, -s),
        elbow_r=78.0 + 12.0 * max(0.0,  s),
        arm_out_l=5.0, arm_out_r=5.0,
    )

# 4. StrafeLeft (24 frames = 0.8s, pernas abrem para fora sem cruzar)
def anim_strafe_left(ph):
    s = math.sin(ph)
    out_l = max(0.0,  s)
    out_r = max(0.0, -s)
    return dict(
        bob=-0.03 + 0.022 * math.cos(2.0 * ph),
        hips_pitch=10.0,
        spine_pitch=12.0,
        spine_roll=5.0,
        hip_l=14.0, hip_r=14.0,
        knee_l=22.0 + 22.0 * out_l,
        knee_r=22.0 + 22.0 * out_r,
        abd_l=18.0 * out_l,
        abd_r=18.0 * out_r,
        swing_l=14.0 + 6.0 * out_r,
        swing_r=14.0 + 6.0 * out_l,
        elbow_l=52.0, elbow_r=52.0,
        arm_out_l=7.0, arm_out_r=7.0,
    )

# 5. StrafeRight (24 frames = 0.8s, espelho do StrafeLeft sem cruzar)
def anim_strafe_right(ph):
    s = math.sin(ph)
    out_r = max(0.0,  s)
    out_l = max(0.0, -s)
    return dict(
        bob=-0.03 + 0.022 * math.cos(2.0 * ph),
        hips_pitch=10.0,
        spine_pitch=12.0,
        spine_roll=-5.0,
        hip_l=14.0, hip_r=14.0,
        knee_l=22.0 + 22.0 * out_l,
        knee_r=22.0 + 22.0 * out_r,
        abd_l=18.0 * out_l,
        abd_r=18.0 * out_r,
        swing_l=14.0 + 6.0 * out_r,
        swing_r=14.0 + 6.0 * out_l,
        elbow_l=52.0, elbow_r=52.0,
        arm_out_l=7.0, arm_out_r=7.0,
    )

# 6. WalkBack (30 frames = 1.0s, ciclo inverso da caminhada)
def anim_walk_back(ph):
    rp = -ph
    s = math.sin(rp)
    kl = max(0.0, math.cos(rp + 0.15))
    kr = max(0.0, math.cos(rp + math.pi + 0.15))
    return dict(
        bob=0.018 * math.cos(2.0 * rp),
        hips_yaw=-4.0 * s,
        spine_yaw=5.0 * s,
        spine_pitch=-3.0,
        hip_l=20.0 * s,
        hip_r=-20.0 * s,
        knee_l=4.0 + 30.0 * kl,
        knee_r=4.0 + 30.0 * kr,
        foot_l=-6.0 * s,
        foot_r=6.0 * s,
        swing_l=-16.0 * s,
        swing_r=16.0 * s,
        elbow_l=20.0 + 10.0 * max(0.0, -s),
        elbow_r=20.0 + 10.0 * max(0.0,  s),
        arm_out_l=3.0, arm_out_r=3.0,
    )

make_action("Idle",        60, 4, anim_idle)
make_action("Walk",        30, 2, anim_walk)
make_action("Run",         20, 2, anim_run)
make_action("StrafeLeft",  24, 2, anim_strafe_left)
make_action("StrafeRight", 24, 2, anim_strafe_right)
make_action("WalkBack",    30, 2, anim_walk_back)

bpy.ops.object.mode_set(mode='OBJECT')

out_path = os.path.abspath(r"assets/models/homen.glb")
valid_props = set(p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties)

kwargs = {
    "filepath": out_path,
    "export_format": "GLB",
    "export_animations": True,
    "export_yup": True,
}
if "export_animation_mode" in valid_props:
    kwargs["export_animation_mode"] = "NLA_TRACKS"
elif "export_nla_strips" in valid_props:
    kwargs["export_nla_strips"] = True
if "export_force_sampling" in valid_props:
    kwargs["export_force_sampling"] = True

bpy.ops.export_scene.gltf(**kwargs)
print("OK! homen.glb reexportado com eixos anatomicos corretos:", out_path)