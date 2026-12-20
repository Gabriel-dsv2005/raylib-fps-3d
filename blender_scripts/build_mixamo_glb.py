import bpy, os, math
from mathutils import Vector, Matrix, Quaternion

FBX_DIR = r"C:\Users\gabrd\Downloads"
BASE_FBX = os.path.join(FBX_DIR, "T-Pose.fbx")

ANIM_FILES = [
    ("Idle",           "Idle.fbx"),
    ("Walk",           "Walking.fbx"),
    ("Run",            "Fast Run.fbx"),
    ("WalkBack",       "Walking Backwards.fbx"),
    ("StrafeLeft",     "Left Strafe.fbx"),
    ("StrafeRight",    "Right Strafe.fbx"),
    ("Jump",           "Jumping.fbx"),
    ("Slide",          "Running Slide.fbx"),
    ("CrouchIdle",     "Crouching Idle.fbx"),
    ("CrouchWalk",     "Crouched Walking.fbx"),
    ("CrouchWalkBack", "Crouch Walk Back.fbx"),
]

def short_name(name):
    return name.split(":")[-1]

def rot3(mat):
    return mat.to_3x3().normalized()

def ensure_object_mode():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')

def ortho_mat(first_dir, second_dir, fallback_dir):
    x = first_dir.normalized()
    proj = second_dir - second_dir.dot(x) * x
    if proj.length < 1e-4:
        proj = fallback_dir - fallback_dir.dot(x) * x
    y = proj.normalized()
    z = x.cross(y).normalized()
    return Matrix((x, y, z)).transposed()

# ---------------------------------------------------------
# Carrega o personagem base (T-Pose.fbx)
# ---------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
if not os.path.exists(BASE_FBX):
    raise SystemExit(f"ERRO: {BASE_FBX} nao encontrado!")

bpy.ops.import_scene.fbx(filepath=BASE_FBX)

for obj in list(bpy.data.objects):
    if obj.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(obj, do_unlink=True)

arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
if not arm:
    raise SystemExit("ERRO: Armature nao encontrada no T-Pose.fbx!")

for act in list(bpy.data.actions):
    bpy.data.actions.remove(act)
if arm.animation_data:
    arm.animation_data_clear()

ensure_object_mode()
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    if obj.type in ('ARMATURE', 'MESH'):
        obj.select_set(True)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

dst_by_short = {short_name(b.name): b for b in arm.data.bones}

topo_bones = []
def visit(b):
    topo_bones.append(b)
    for ch in b.children:
        visit(ch)
for root_b in arm.data.bones:
    if root_b.parent is None:
        visit(root_b)

def bhead(sn):
    return dst_by_short[sn].head_local.copy()

def bdir(sn, child_sn=None):
    if child_sn and child_sn in dst_by_short:
        return (bhead(child_sn) - bhead(sn)).normalized()
    b = dst_by_short[sn]
    return (b.tail_local - b.head_local).normalized()

# Eixos anatomicos REAIS do esqueleto em metros (Z-up)
p_hips = bhead("Hips")
p_head = bhead("Head")
UP = (p_head - p_hips).normalized()
LEFT = bhead("LeftArm") - bhead("RightArm")
LEFT = (LEFT - LEFT.dot(UP) * UP).normalized()
FORWARD = LEFT.cross(UP).normalized()

def vec_luf(l, u, f):
    return l * LEFT + u * UP + f * FORWARD

sh_r = bhead("RightArm")
sh_l = bhead("LeftArm")
sh_mid = 0.5 * (sh_r + sh_l)

len_u_r = (bhead("RightForeArm") - sh_r).length
len_f_r = (bhead("RightHand") - bhead("RightForeArm")).length
len_u_l = (bhead("LeftForeArm") - sh_l).length
len_f_l = (bhead("LeftHand") - bhead("LeftForeArm")).length
reach = 0.5 * ((len_u_r + len_f_r) + (len_u_l + len_f_l))

print(f"SKELETON -> reach={reach:.3f}m sh_width={(sh_l - sh_r).length:.3f}m")

def solve_arm_ik(shoulder_pos, target_pos, pole_dir, l1, l2):
    dv = target_pos - shoulder_pos
    dist = max(0.08, min(dv.length, (l1 + l2) * 0.985))
    u = dv.normalized()
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2.0 * dist)
    y = math.sqrt(max(0.0, l1 * l1 - x * x))
    bend = pole_dir - pole_dir.dot(u) * u
    if bend.length < 1e-4:
        bend = (-UP) - (-UP).dot(u) * u
    bend.normalize()
    elbow_pos = shoulder_pos + u * x + bend * y
    return (elbow_pos - shoulder_pos).normalized(), (target_pos - elbow_pos).normalized()

def make_arm_delta(side, hand_luf, pole_luf, palm_luf, hand_dir_override=None):
    if side == "R":
        s_pos, l1, l2 = sh_r, len_u_r, len_f_r
        arm_n, fore_n, hand_n = "RightArm", "RightForeArm", "RightHand"
        mid_n = "RightHandMiddle1"
    else:
        s_pos, l1, l2 = sh_l, len_u_l, len_f_l
        arm_n, fore_n, hand_n = "LeftArm", "LeftForeArm", "LeftHand"
        mid_n = "LeftHandMiddle1"

    target = sh_mid + vec_luf(*hand_luf) * reach
    pole = vec_luf(*pole_luf).normalized()
    t_arm, t_fore = solve_arm_ik(s_pos, target, pole, l1, l2)

    rest_arm_d = bdir(arm_n, fore_n)
    rest_fore_d = bdir(fore_n, hand_n)
    rest_hand_d = bdir(hand_n, mid_n) if mid_n in dst_by_short else bdir(hand_n)

    # Braco superior: alinha eixo principal e evita torcao extrema usando -UP
    r_arm = ortho_mat(t_arm, -UP, FORWARD) @ ortho_mat(rest_arm_d, -UP, FORWARD).inverted()

    # Antebraco e mao: alinha palma diretamente com a direcao desejada
    palm_d = vec_luf(*palm_luf).normalized()
    hand_d = vec_luf(*hand_dir_override).normalized() if hand_dir_override else t_fore
    r_fore = ortho_mat(t_fore, palm_d, UP) @ ortho_mat(rest_fore_d, -UP, FORWARD).inverted()
    r_hand = ortho_mat(hand_d, palm_d, UP) @ ortho_mat(rest_hand_d, -UP, FORWARD).inverted()

    return {arm_n: r_arm, fore_n: r_fore, hand_n: r_hand}

def make_pose(r_cfg, l_cfg, r_curl, l_curl):
    d = {}
    d.update(make_arm_delta("R", *r_cfg))
    d.update(make_arm_delta("L", *l_cfg))
    return {"deltas": d, "curl_r": r_curl, "curl_l": l_curl}

# Calcula curvatura natural dos dedos no espaco de descanso usando produto vetorial
FINGER_NAMES = ("Index", "Middle", "Ring", "Pinky", "Thumb")
def build_finger_curls(side_prefix, curl_spec):
    out = {}
    base_dir = bdir(side_prefix + "HandMiddle1") if (side_prefix + "HandMiddle1") in dst_by_short else (LEFT if side_prefix == "Left" else -LEFT)
    finger_axis = base_dir.cross(-UP)
    if finger_axis.length < 1e-4:
        finger_axis = -FORWARD if side_prefix == "Left" else FORWARD
    finger_axis.normalize()

    for fname in FINGER_NAMES:
        c1, c2, c3 = curl_spec[fname]
        totals = [c1, c1 + c2, c1 + c2 + c3, c1 + c2 + c3]
        for idx in (1, 2, 3, 4):
            sn = f"{side_prefix}Hand{fname}{idx}"
            if sn not in dst_by_short:
                continue
            ang = totals[idx - 1]
            if fname == "Thumb":
                t_dir = bdir(side_prefix + "HandThumb1") if (side_prefix + "HandThumb1") in dst_by_short else base_dir
                t_axis = t_dir.cross(-UP)
                if t_axis.length < 1e-4:
                    t_axis = finger_axis
                out[sn] = Matrix.Rotation(math.radians(ang), 3, t_axis.normalized())
            else:
                out[sn] = Matrix.Rotation(math.radians(ang), 3, finger_axis)
    return out

CURL_GRIP_TIGHT = {
    "Index":  (48, 68, 42),
    "Middle": (52, 72, 42),
    "Ring":   (55, 72, 42),
    "Pinky":  (58, 70, 40),
    "Thumb":  (28, 22, 16),
}
CURL_CRADLE = {
    "Index":  (32, 44, 24),
    "Middle": (35, 46, 26),
    "Ring":   (38, 48, 26),
    "Pinky":  (42, 48, 26),
    "Thumb":  (20, 14, 10),
}

# Poses com IK 2-ossos relativo ao ponto medio dos ombros (L=esq, U=cima, F=frente)
WEAPON_POSES = {
    "Rifle": make_pose(
        r_cfg=((-0.20, -0.24, 0.46), (-0.75, -0.95, -0.10), (1.0, 0.0, 0.0), (0.05, 0.10, 0.99)),
        l_cfg=((-0.08, -0.18, 0.78), ( 0.35, -1.00,  0.15), (-0.25, 0.95, 0.10), (-0.20, 0.15, 0.96)),
        r_curl=build_finger_curls("Right", CURL_GRIP_TIGHT),
        l_curl=build_finger_curls("Left",  CURL_CRADLE),
    ),
    "Pistol": make_pose(
        r_cfg=((-0.04, -0.08, 0.80), (-0.75, -0.80, 0.05), (1.0, 0.0, 0.0), (0.0, 0.05, 1.0)),
        l_cfg=(( 0.02, -0.10, 0.77), ( 0.75, -0.80, 0.05), (-1.0, 0.15, 0.0), (-0.15, 0.08, 0.98)),
        r_curl=build_finger_curls("Right", CURL_GRIP_TIGHT),
        l_curl=build_finger_curls("Left",  CURL_GRIP_TIGHT),
    ),
    "Knife": make_pose(
        r_cfg=((-0.30, -0.24, 0.54), (-0.80, -0.85, -0.15), (0.95, 0.25, 0.0), (0.15, 0.10, 0.98)),
        l_cfg=(( 0.28, -0.20, 0.48), ( 0.80, -0.85, -0.15), (-0.90, 0.25, 0.0), (-0.15, 0.15, 0.97)),
        r_curl=build_finger_curls("Right", CURL_GRIP_TIGHT),
        l_curl=build_finger_curls("Left",  CURL_GRIP_TIGHT),
    ),
}

ARM_OVERRIDE_BONES = {"LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand"}

# ---------------------------------------------------------
# FASE 1: Importa cada FBX do Mixamo e extrai deltas globais
# ---------------------------------------------------------
scene = bpy.context.scene
clips = {}

for clip_name, fbx_name in ANIM_FILES:
    fbx_path = os.path.join(FBX_DIR, fbx_name)
    if not os.path.exists(fbx_path):
        print(f"AVISO: nao encontrado, pulando: {fbx_path}")
        continue

    ensure_object_mode()
    before_objs = set(bpy.data.objects)
    before_acts = set(bpy.data.actions)

    bpy.ops.import_scene.fbx(filepath=fbx_path)

    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    temp_arm = next((o for o in new_objs if o.type == 'ARMATURE'), None)
    if not temp_arm:
        print(f"AVISO: sem Armature em {fbx_name}")
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        continue

    act = temp_arm.animation_data.action if temp_arm.animation_data else None
    if act is None:
        new_acts = [a for a in bpy.data.actions if a not in before_acts]
        if new_acts:
            act = new_acts[0]
            temp_arm.animation_data_create()
            temp_arm.animation_data.action = act

    if act is None:
        print(f"AVISO: sem Action em {fbx_name}")
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        continue

    f0 = int(round(act.frame_range[0]))
    f1 = int(round(act.frame_range[1]))
    if f1 <= f0:
        f1 = f0 + 1

    step = 1 if (f1 - f0) <= 45 else 2
    sample_frames = list(range(f0, f1 + 1, step))
    if sample_frames[-1] != f1:
        sample_frames.append(f1)

    Mw_src = temp_arm.matrix_world.decompose()[1].to_matrix()
    src_rest_w = {short_name(b.name): (Mw_src @ rot3(b.matrix_local)) for b in temp_arm.data.bones}
    hips_src_bone = next((b for b in temp_arm.data.bones if short_name(b.name) == "Hips"), None)
    hips_src_pb = temp_arm.pose.bones.get(hips_src_bone.name) if hips_src_bone else None
    hips_rest_w = (temp_arm.matrix_world @ hips_src_bone.head_local) if hips_src_bone else Vector((0, 0, 0))

    frames_data = []
    min_z, max_z = 999.0, -999.0
    knee_angles = []
    for f in sample_frames:
        scene.frame_set(f)
        deltas = {}
        for pb_src in temp_arm.pose.bones:
            sn = short_name(pb_src.name)
            S_pose = Mw_src @ rot3(pb_src.matrix)
            D_world = S_pose @ src_rest_w[sn].inverted()
            deltas[sn] = D_world.to_quaternion()

        hips_z = 0.0
        if hips_src_pb is not None:
            hips_pose_w = temp_arm.matrix_world @ hips_src_pb.head
            hips_z = (hips_pose_w - hips_rest_w).z
        min_z = min(min_z, hips_z)
        max_z = max(max_z, hips_z)

        # Medida rapida de flexao do joelho esquerdo (diagnostico)
        lu = next((p for p in temp_arm.pose.bones if short_name(p.name) == "LeftUpLeg"), None)
        ll = next((p for p in temp_arm.pose.bones if short_name(p.name) == "LeftLeg"), None)
        if lu and ll:
            v1 = (ll.head - lu.head).normalized()
            v2 = (ll.tail - ll.head).normalized()
            knee_angles.append(math.degrees(v1.angle(v2)))

        frames_data.append((1 + (f - f0), deltas, hips_z))

    clips[clip_name] = (1 + (f1 - f0), frames_data)
    avg_knee = sum(knee_angles) / max(1, len(knee_angles))
    print(f"DIAG [{clip_name:14s}] frames={f0}..{f1} hips_z={min_z:+.3f}..{max_z:+.3f}m knee_avg={avg_knee:.1f}deg")

    ensure_object_mode()
    for o in list(bpy.data.objects):
        if o not in before_objs:
            bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.actions):
        if a not in before_acts:
            bpy.data.actions.remove(a, do_unlink=True)

# ---------------------------------------------------------
# FASE 2: Cria NLA Tracks (Base + Rifle + Pistol + Knife)
# ---------------------------------------------------------
scene.render.fps = 30
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')

arm.animation_data_create()
spine2_bone = dst_by_short.get("Spine2") or dst_by_short.get("Spine1")
spine2_rest_inv = rot3(spine2_bone.matrix_local).inverted() if spine2_bone else Matrix.Identity(3)
r_hand_bone = dst_by_short.get("RightHand")
l_hand_bone = dst_by_short.get("LeftHand")
r_hand_rest_inv = rot3(r_hand_bone.matrix_local).inverted() if r_hand_bone else Matrix.Identity(3)
l_hand_rest_inv = rot3(l_hand_bone.matrix_local).inverted() if l_hand_bone else Matrix.Identity(3)

MODES = ["Base", "Rifle", "Pistol", "Knife"]

for clip_name, (end_frame, frames_data) in clips.items():
    for mode in MODES:
        action_name = f"{mode}_{clip_name}"
        action = bpy.data.actions.new(name=action_name)
        arm.animation_data.action = action

        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)

        last_quats = {}

        for out_f, deltas, hips_z in frames_data:
            R_pose_cur = {}

            for b in topo_bones:
                pb = arm.pose.bones.get(b.name)
                if not pb:
                    continue

                sn = short_name(b.name)
                R_rest = rot3(b.matrix_local)

                if mode != "Base" and sn in ARM_OVERRIDE_BONES and spine2_bone is not None:
                    D_s2 = R_pose_cur[spine2_bone.name] @ spine2_rest_inv
                    R_desired = D_s2 @ WEAPON_POSES[mode]["deltas"][sn] @ R_rest
                elif mode != "Base" and sn in WEAPON_POSES[mode]["curl_r"] and r_hand_bone is not None:
                    D_h = R_pose_cur[r_hand_bone.name] @ r_hand_rest_inv
                    R_desired = D_h @ WEAPON_POSES[mode]["curl_r"][sn] @ R_rest
                elif mode != "Base" and sn in WEAPON_POSES[mode]["curl_l"] and l_hand_bone is not None:
                    D_h = R_pose_cur[l_hand_bone.name] @ l_hand_rest_inv
                    R_desired = D_h @ WEAPON_POSES[mode]["curl_l"][sn] @ R_rest
                else:
                    dq = deltas.get(sn)
                    D_world = dq.to_matrix() if dq is not None else Matrix.Identity(3)
                    R_desired = D_world @ R_rest

                if b.parent and b.parent.name in R_pose_cur:
                    P_rest = rot3(b.parent.matrix_local)
                    P_pose = R_pose_cur[b.parent.name]
                    R_basis = R_rest.inverted() @ P_rest @ P_pose.inverted() @ R_desired
                else:
                    R_basis = R_rest.inverted() @ R_desired

                q = R_basis.to_quaternion()
                if b.name in last_quats and last_quats[b.name].dot(q) < 0.0:
                    q.negate()
                last_quats[b.name] = q.copy()

                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = q
                pb.keyframe_insert(data_path="rotation_quaternion", frame=out_f)

                if sn == "Hips":
                    pb.location = R_rest.inverted() @ Vector((0.0, 0.0, hips_z))
                    pb.keyframe_insert(data_path="location", frame=out_f)

                R_pose_cur[b.name] = R_desired

        track = arm.animation_data.nla_tracks.new()
        track.name = action_name
        track.mute = False
        strip = track.strips.new(action_name, 1, action)
        strip.name = action_name
        if hasattr(strip, "action_slot") and getattr(strip, "action_slot", None) is None:
            slots = getattr(action, "slots", None)
            if slots and len(slots) > 0:
                strip.action_slot = slots[0]
        arm.animation_data.action = None

ensure_object_mode()
scene.frame_set(1)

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
print(f"OK! {len(clips) * len(MODES)} animacoes exportadas em {out_path}")