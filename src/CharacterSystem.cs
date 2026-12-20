using Raylib_cs;
using System.Globalization;
using System.Numerics;
using System.Reflection;
using System.Runtime.InteropServices;

namespace Game;

public class CharacterSystem
{
    public string CurrentAnimName { get; private set; } = "Rifle_Idle";
    public float BodyYaw { get; private set; } = 0.0f;
    public bool IsUnarmed => _unarmedMode;

    private Model _model;
    private ModelAnimation[] _anims;
    private readonly Dictionary<string, int> _animIndex = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, float> _animDuration = new(StringComparer.OrdinalIgnoreCase);
    private int[] _animFrameCounts = Array.Empty<int>();

    private int _currentIdx = 0;
    private int _currentFrame = 0;
    private int _rightHandBoneIdx = -1;
    private string _currentState = "Idle";
    private float _elapsed = 0.0f;
    private bool _unarmedMode = false;
    private bool _yawInitialized = false;

    public CharacterSystem(Shader lightShader, string modelPath = "assets/models/homen.glb")
    {
        _model = Raylib.LoadModel(modelPath);

        unsafe
        {
            for (int i = 0; i < _model.MaterialCount; i++)
                _model.Materials[i].Shader = lightShader;

            int animCount = 0;
            ModelAnimation* ptr = Raylib.LoadModelAnimations(modelPath, ref animCount);
            _anims = new ModelAnimation[animCount];
            _animFrameCounts = new int[animCount];
            for (int i = 0; i < animCount; i++)
            {
                _anims[i] = ptr[i];
                _animFrameCounts[i] = ReadFrameCount(_anims[i]);
            }

            var bones = _model.Skeleton.BonesAsSpan();
            for (int b = 0; b < bones.Length; b++)
            {
                fixed (sbyte* namePtr = bones[b].Name)
                {
                    string boneName = Marshal.PtrToStringAnsi((IntPtr)namePtr) ?? "";
                    if (boneName.Contains("RightHand", StringComparison.OrdinalIgnoreCase) &&
                        !boneName.Contains("Index") && !boneName.Contains("Middle") &&
                        !boneName.Contains("Ring") && !boneName.Contains("Pinky") &&
                        !boneName.Contains("Thumb"))
                    {
                        _rightHandBoneIdx = b;
                        break;
                    }
                }
            }
        }

        LoadAnimationMap("assets/models/homen_anims.txt");
    }

    private void LoadAnimationMap(string mapPath)
    {
        if (!File.Exists(mapPath)) return;
        foreach (string raw in File.ReadAllLines(mapPath))
        {
            string line = raw.Trim();
            if (string.IsNullOrEmpty(line)) continue;
            string[] parts = line.Split(',');
            if (parts.Length < 3) continue;
            if (!int.TryParse(parts[0], out int idx)) continue;
            string name = parts[1].Trim();
            if (!float.TryParse(parts[2], NumberStyles.Float, CultureInfo.InvariantCulture, out float dur))
                dur = 1.0f;

            if (idx >= 0 && idx < _anims.Length)
            {
                _animIndex[name] = idx;
                _animDuration[name] = MathF.Max(0.1f, dur);
            }
        }
    }

    private static int ReadFrameCount(ModelAnimation anim)
    {
        var t = typeof(ModelAnimation);
        const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
        var field = t.GetField("FrameCount", flags) ?? t.GetField("frameCount", flags);
        if (field != null) return Math.Max(1, Convert.ToInt32(field.GetValue(anim)));
        var prop = t.GetProperty("FrameCount", flags) ?? t.GetProperty("frameCount", flags);
        if (prop != null) return Math.Max(1, Convert.ToInt32(prop.GetValue(anim)));
        return 30;
    }

    private int FindAnim(string exactName, string fallbackState)
    {
        if (_animIndex.TryGetValue(exactName, out int idx)) return idx;
        string baseKey = $"Base_{fallbackState}";
        if (_animIndex.TryGetValue(baseKey, out int baseIdx)) return baseIdx;
        if (_animIndex.TryGetValue(fallbackState, out int rawIdx)) return rawIdx;
        return 0;
    }

    private float GetDuration(string exactName, string fallbackState)
    {
        if (_animDuration.TryGetValue(exactName, out float dur)) return dur;
        string baseKey = $"Base_{fallbackState}";
        if (_animDuration.TryGetValue(baseKey, out float baseDur)) return baseDur;
        if (_animDuration.TryGetValue(fallbackState, out float rawDur)) return rawDur;
        return 1.0f;
    }

    public void Update(float dt, Player player, float cameraYawDeg, int weaponSlot = 1)
    {
        if (_anims.Length == 0) return;

        if (!_yawInitialized)
        {
            BodyYaw = cameraYawDeg;
            _yawInitialized = true;
        }

        if (Raylib.IsKeyPressed(KeyboardKey.B))
            _unarmedMode = !_unarmedMode;

        bool w = player.IsMovingForward;
        bool s = player.IsMovingBackward;
        bool a = player.IsStrafingLeft;
        bool d = player.IsStrafingRight;

        string state;
        if (player.IsSliding)
        {
            state = "Slide";
        }
        else if (!player.IsGrounded)
        {
            state = "Jump";
        }
        else if (player.IsCrouching)
        {
            if (s) state = "CrouchWalkBack";
            else if (w || a || d) state = "CrouchWalk";
            else state = "CrouchIdle";
        }
        else
        {
            if (w && !s && player.IsSprinting) state = "Run";
            else if (w) state = "Walk";
            else if (s) state = "WalkBack";
            else if (a) state = "StrafeLeft";
            else if (d) state = "StrafeRight";
            else state = "Idle";
        }

        string weaponPrefix = _unarmedMode
            ? "Base"
            : (weaponSlot == 3 ? "Pistol" : (weaponSlot == 4 ? "Knife" : "Rifle"));

        string fullKey = $"{weaponPrefix}_{state}";
        int nextIdx = Math.Clamp(FindAnim(fullKey, state), 0, _anims.Length - 1);

        if (state != _currentState)
        {
            _currentState = state;
            _elapsed = state == "Slide" ? 0.35f : 0.0f;
        }
        _currentIdx = nextIdx;
        CurrentAnimName = fullKey;

        // Armado segue a mira quase direto (deadzone 12°); desarmado permite olhar até 45°
        float diff = WrapAngle(cameraYawDeg - BodyYaw);
        float maxOffset = _unarmedMode ? 45.0f : 12.0f;
        if (player.IsMoving || player.IsSliding)
            BodyYaw += diff * Math.Clamp(dt * 12.0f, 0.0f, 1.0f);
        else if (MathF.Abs(diff) > maxOffset)
            BodyYaw += (diff - MathF.Sign(diff) * maxOffset) * Math.Clamp(dt * 8.0f, 0.0f, 1.0f);

        float duration = GetDuration(fullKey, state);
        bool loop = state != "Jump" && state != "Slide";
        float speedScale = state == "Slide" ? 3.2f : (state == "Jump" ? 2.2f : (state == "Run" ? 1.15f : 1.0f));

        _elapsed += dt * speedScale;
        if (loop)
            _elapsed %= duration;
        else
            _elapsed = MathF.Min(_elapsed, duration - 0.001f);

        int totalFrames = _animFrameCounts[_currentIdx];
        _currentFrame = Math.Clamp((int)((_elapsed / duration) * totalFrames), 0, totalFrames - 1);
        Raylib.UpdateModelAnimation(_model, _anims[_currentIdx], _currentFrame);
    }

    public unsafe Matrix4x4 GetRightHandWorldMatrix(Vector3 characterPosition)
    {
        float yawRad = BodyYaw * (MathF.PI / 180.0f);
        Matrix4x4 modelWorld = Matrix4x4.CreateRotationY(yawRad) * Matrix4x4.CreateTranslation(characterPosition);

        if (_anims.Length == 0 || _rightHandBoneIdx < 0 || _rightHandBoneIdx >= _anims[_currentIdx].BoneCount)
        {
            // Fallback aproximado na altura da mão direita
            Matrix4x4 fallbackLocal = Matrix4x4.CreateTranslation(new Vector3(-0.22f, 1.32f, 0.32f));
            return fallbackLocal * modelWorld;
        }

        Transform pose = _anims[_currentIdx].GetKeyFramePoseAsSpan(_currentFrame)[_rightHandBoneIdx];
        Matrix4x4 boneLocal =
            Matrix4x4.CreateScale(pose.Scale) *
            Matrix4x4.CreateFromQuaternion(pose.Rotation) *
            Matrix4x4.CreateTranslation(pose.Translation);

        return boneLocal * modelWorld;
    }

    private static float WrapAngle(float angle)
    {
        while (angle > 180.0f) angle -= 360.0f;
        while (angle < -180.0f) angle += 360.0f;
        return angle;
    }

    public void Draw(Vector3 position)
    {
        Raylib.DrawModelEx(_model, position, Vector3.UnitY, BodyYaw, Vector3.One, Color.White);
    }

    public void Dispose()
    {
        Raylib.UnloadModel(_model);
    }
}