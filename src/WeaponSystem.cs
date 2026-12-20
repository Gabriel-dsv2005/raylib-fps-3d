using Raylib_cs;
using System.Numerics;

namespace Game;

public class WeaponSystem
{
    public float AimLerp { get; private set; }
    public float FlashAlpha => Math.Clamp(_muzzleFlashTimer * 18.0f, 0.0f, 1.0f);
    public string CurrentWeaponName => _weapons[_currentIndex].Name;
    public int CurrentWeaponSlot => _currentIndex + 1;
    public bool IsSniperScoped => _currentIndex == 1 && AimLerp > 0.7f;

    private readonly WeaponDef[] _weapons;
    private int _currentIndex = 0;
    private Camera3D _weaponCamera;

    private int _animFrame = 0;
    private bool _isFiring = false;
    private float _recoilOffset = 0.0f;
    private float _muzzleFlashTimer = 0.0f;
    private float _fireCooldown = 0.0f;
    private float _spread = 0.0f;

    private readonly Random _rng = new();
    private readonly List<Bullet> _bullets = new();
    private readonly List<ImpactMark> _impacts = new();

    public WeaponSystem(Shader lightShader)
    {
        _weapons = new[]
        {
            new WeaponDef("AK-47",   "assets/models/ak47.glb",   lightShader, 0.11f, true,  0.025f, 0.085f, new Vector3(-0.32f, -0.26f, 0.72f), new Vector3(0.0f, -0.068f, 0.52f), 0.90f, 0.65f, false),
            new WeaponDef("SNIPER",  "assets/models/sniper.glb", lightShader, 0.85f, false, 0.045f, 0.14f,  new Vector3(-0.30f, -0.25f, 0.76f), new Vector3(0.0f, -0.085f, 0.48f), 0.82f, 0.85f, false),
            new WeaponDef("PISTOLA", "assets/models/pistol.glb", lightShader, 0.22f, false, 0.018f, 0.065f, new Vector3(-0.28f, -0.23f, 0.58f), new Vector3(0.0f, -0.062f, 0.46f), 1.15f, 0.30f, false),
            new WeaponDef("FACA",    "assets/models/knife.glb",  lightShader, 0.38f, false, 0.0f,   0.09f,  new Vector3(-0.30f, -0.24f, 0.52f), new Vector3(-0.18f, -0.18f, 0.48f), 1.05f, 0.0f, true)
        };

        _weaponCamera = new Camera3D
        {
            Position = Vector3.Zero,
            Target = new Vector3(0.0f, 0.0f, 1.0f),
            Up = new Vector3(0.0f, 1.0f, 0.0f),
            FovY = 60.0f,
            Projection = CameraProjection.Perspective
        };
    }

    public void Update(float dt, Player player, World world, TargetSystem targets, AudioSystem audio, Camera3D? aimCam = null, TouchControls? touch = null)
    {
        // Troca de arma (teclas 1..4 ou scroll do mouse)
        if (Raylib.IsKeyPressed(KeyboardKey.One))   SelectWeapon(0);
        if (Raylib.IsKeyPressed(KeyboardKey.Two))   SelectWeapon(1);
        if (Raylib.IsKeyPressed(KeyboardKey.Three)) SelectWeapon(2);
        if (Raylib.IsKeyPressed(KeyboardKey.Four))  SelectWeapon(3);

        float wheel = Raylib.GetMouseWheelMove();
        if (wheel > 0.1f)  SelectWeapon((_currentIndex + _weapons.Length - 1) % _weapons.Length);
        if (wheel < -0.1f || (touch != null && touch.NextWeaponPressed)) SelectWeapon((_currentIndex + 1) % _weapons.Length);

        var w = _weapons[_currentIndex];

        bool isAiming = !w.IsMelee && (Raylib.IsMouseButtonDown(MouseButton.Right) || (touch != null && touch.AimHeld));
        float targetAim = isAiming ? 1.0f : 0.0f;
        AimLerp += (targetAim - AimLerp) * Math.Clamp(dt * 12.0f, 0.0f, 1.0f);

        // Zoom extra para a Sniper quando em ADS
        if (IsSniperScoped)
            player.Camera.FovY += (18.0f - player.Camera.FovY) * Math.Clamp(dt * 14.0f, 0.0f, 1.0f);

        float baseSpread = isAiming ? 0.001f : (player.IsMoving ? w.BaseSpread * 1.8f : w.BaseSpread);
        _spread = Math.Clamp(_spread + (baseSpread - _spread) * Math.Clamp(dt * 8.0f, 0.0f, 1.0f), 0.0f, 0.10f);

        _fireCooldown -= dt;
        bool trigger = w.IsAuto
            ? (Raylib.IsMouseButtonDown(MouseButton.Left) || (touch != null && touch.FireHeld))
            : (Raylib.IsMouseButtonPressed(MouseButton.Left) || (touch != null && touch.FirePressed));

        if (trigger && _fireCooldown <= 0.0f)
        {
            _fireCooldown = w.FireRate;
            _isFiring = true;
            _animFrame = 0;
            _recoilOffset = isAiming ? w.Recoil * 0.55f : w.Recoil;

            Camera3D shootCam = aimCam ?? player.Camera;
            Vector3 forward = Vector3.Normalize(shootCam.Target - shootCam.Position);

            if (w.IsMelee)
            {
                audio.PlayJump(); // Som curto de golpe
                Ray meleeRay = new Ray(shootCam.Position, forward);
                targets.CheckHit(meleeRay, audio);
            }
            else
            {
                _muzzleFlashTimer = 0.055f;
                if (_currentIndex == 1) audio.PlaySniper();
                else if (_currentIndex == 2) audio.PlayPistol();
                else audio.PlayShot();

                Vector3 right = Vector3.Normalize(Vector3.Cross(forward, Vector3.UnitY));
                Vector3 up = Vector3.Cross(right, forward);
                float rx = ((float)_rng.NextDouble() * 2.0f - 1.0f) * _spread;
                float ry = ((float)_rng.NextDouble() * 2.0f - 1.0f) * _spread;
                Vector3 bulletDir = Vector3.Normalize(forward + right * rx + up * ry);

                _spread = Math.Clamp(_spread + (isAiming ? 0.004f : 0.014f), 0.0f, 0.10f);

                Vector3 tracerOrigin = aimCam.HasValue
                    ? player.Camera.Position + bulletDir * 0.6f
                    : shootCam.Position + bulletDir * 0.6f;
                _bullets.Add(new Bullet(tracerOrigin, bulletDir * 95.0f, 1.5f));

                Ray shootRay = new Ray(shootCam.Position, bulletDir);
                if (!targets.CheckHit(shootRay, audio))
                {
                    RayCollision hit = world.Raycast(shootRay);
                    if (hit.Hit)
                    {
                        audio.PlayImpact();
                        _impacts.Add(new ImpactMark(hit.Point + hit.Normal * 0.02f, hit.Normal, 6.0f));
                        if (_impacts.Count > 45) _impacts.RemoveAt(0);
                    }
                }
            }
        }

        if (_isFiring && w.Anims.Length > 0)
        {
            _animFrame++;
            if (_animFrame >= 15) { _animFrame = 0; _isFiring = false; }
            Raylib.UpdateModelAnimation(w.Model, w.Anims[0], _animFrame);
        }

        _recoilOffset = MathF.Max(0.0f, _recoilOffset - dt * 0.55f);
        _muzzleFlashTimer = MathF.Max(0.0f, _muzzleFlashTimer - dt);

        for (int i = _bullets.Count - 1; i >= 0; i--)
        {
            _bullets[i].Pos += _bullets[i].Vel * dt;
            _bullets[i].Life -= dt;
            if (_bullets[i].Life <= 0.0f) _bullets.RemoveAt(i);
        }

        for (int i = _impacts.Count - 1; i >= 0; i--)
        {
            _impacts[i].Life -= dt;
            if (_impacts[i].Life <= 0.0f) _impacts.RemoveAt(i);
        }
    }

    private void SelectWeapon(int idx)
    {
        if (idx == _currentIndex) return;
        _currentIndex = idx;
        _isFiring = false;
        _animFrame = 0;
        _recoilOffset = 0.0f;
        _muzzleFlashTimer = 0.0f;
        AimLerp = 0.0f;
    }

    public void DrawWorldEffects()
    {
        foreach (var b in _bullets)
        {
            Raylib.DrawSphere(b.Pos, 0.035f, Color.Yellow);
            Raylib.DrawLine3D(b.Pos, b.Pos - Vector3.Normalize(b.Vel) * 0.85f, Color.Orange);
        }

        foreach (var imp in _impacts)
        {
            float alpha = Math.Clamp(imp.Life / 6.0f, 0.2f, 1.0f);
            Raylib.DrawSphere(imp.Pos, 0.06f, new Color(30, 30, 30, (int)(alpha * 255)));
            if (imp.Life > 5.85f)
                Raylib.DrawSphere(imp.Pos, 0.14f, Color.Orange);
        }
    }

    public void DrawViewmodel()
    {
        if (IsSniperScoped) return; // Quando estiver na luneta da Sniper, desenha o retículo em tela cheia

        var w = _weapons[_currentIndex];
        Raylib.BeginMode3D(_weaponCamera);

        Vector3 hip = w.HipPos + new Vector3(0, 0, -_recoilOffset);
        Vector3 ads = w.AdsPos + new Vector3(0, 0, -_recoilOffset * 0.5f);
        Vector3 pos = Vector3.Lerp(hip, ads, AimLerp);

        Raylib.DrawModelEx(w.Model, pos, Vector3.UnitY, 180.0f, new Vector3(w.Scale, w.Scale, w.Scale), Color.White);

        if (_muzzleFlashTimer > 0.0f && !w.IsMelee)
        {
            Vector3 flashPos = pos + new Vector3(0.0f, 0.01f, w.FlashOffsetZ);
            Raylib.DrawSphere(flashPos, 0.09f, new Color(255, 220, 90, 230));
            Raylib.DrawSphere(flashPos, 0.045f, Color.White);
        }

        Raylib.EndMode3D();
    }

    public void DrawThirdPerson(Matrix4x4 handWorldMatrix, float bodyYawDeg)
    {
        var w = _weapons[_currentIndex];
        float s = w.Scale * 0.90f;

        if (!Matrix4x4.Decompose(handWorldMatrix, out _, out _, out Vector3 handPos))
            return;

        float yawRad = bodyYawDeg * (MathF.PI / 180.0f);
        Vector3 forwardDir = new(MathF.Sin(yawRad), 0.0f, MathF.Cos(yawRad));

        Vector3 worldPos = handPos + forwardDir * (w.IsMelee ? 0.04f : 0.14f) + new Vector3(0.0f, 0.02f, 0.0f);
        Raylib.DrawModelEx(w.Model, worldPos, Vector3.UnitY, bodyYawDeg + 180.0f, new Vector3(s, s, s), Color.White);

        if (_muzzleFlashTimer > 0.0f && !w.IsMelee)
        {
            Vector3 flashWorld = worldPos + forwardDir * (w.FlashOffsetZ * s);
            Raylib.DrawSphere(flashWorld, 0.08f, new Color(255, 220, 90, 230));
        }
    }

    public void DrawCrosshair(int cx, int cy)
    {
        if (IsSniperScoped)
        {
            // Luneta da Sniper em tela cheia
            Raylib.DrawRing(new Vector2(cx, cy), 270, 900, 0, 360, 64, new Color(5, 8, 12, 248));
            Raylib.DrawLine(cx - 270, cy, cx + 270, cy, Color.Black);
            Raylib.DrawLine(cx, cy - 270, cx, cy + 270, Color.Black);
            Raylib.DrawCircle(cx, cy, 2, Color.Red);
            return;
        }

        var w = _weapons[_currentIndex];
        if (w.IsMelee)
        {
            Raylib.DrawCircle(cx, cy, 2, Color.White);
            return;
        }

        if (AimLerp < 0.75f)
        {
            int gap = Math.Clamp((int)(_spread * 420.0f), 4, 24);
            int len = 6;
            Raylib.DrawLine(cx - gap - len, cy, cx - gap, cy, Color.Green);
            Raylib.DrawLine(cx + gap, cy, cx + gap + len, cy, Color.Green);
            Raylib.DrawLine(cx, cy - gap - len, cx, cy - gap, Color.Green);
            Raylib.DrawLine(cx, cy + gap, cx, cy + gap + len, Color.Green);
            Raylib.DrawCircle(cx, cy, 1.5f, Color.White);
        }
        else
        {
            Raylib.DrawCircle(cx, cy, 2.5f, Color.Black);
            Raylib.DrawCircle(cx, cy, 1.5f, Color.Red);
        }
    }

    public void Dispose()
    {
        foreach (var w in _weapons)
            Raylib.UnloadModel(w.Model);
    }

    private class WeaponDef
    {
        public string Name;
        public Model Model;
        public ModelAnimation[] Anims;
        public float FireRate;
        public bool IsAuto;
        public float BaseSpread;
        public float Recoil;
        public Vector3 HipPos;
        public Vector3 AdsPos;
        public float Scale;
        public float FlashOffsetZ;
        public bool IsMelee;

        public WeaponDef(string name, string path, Shader shader, float fireRate, bool isAuto, float baseSpread, float recoil, Vector3 hipPos, Vector3 adsPos, float scale, float flashOffsetZ, bool isMelee)
        {
            Name = name;
            FireRate = fireRate;
            IsAuto = isAuto;
            BaseSpread = baseSpread;
            Recoil = recoil;
            HipPos = hipPos;
            AdsPos = adsPos;
            Scale = scale;
            FlashOffsetZ = flashOffsetZ;
            IsMelee = isMelee;

            Model = Raylib.LoadModel(path);
            unsafe
            {
                for (int i = 0; i < Model.MaterialCount; i++)
                    Model.Materials[i].Shader = shader;

                int animCount = 0;
                ModelAnimation* ptr = Raylib.LoadModelAnimations(path, ref animCount);
                Anims = new ModelAnimation[animCount];
                for (int i = 0; i < animCount; i++)
                    Anims[i] = ptr[i];
            }
        }
    }

    private class Bullet
    {
        public Vector3 Pos;
        public Vector3 Vel;
        public float Life;
        public Bullet(Vector3 pos, Vector3 vel, float life) { Pos = pos; Vel = vel; Life = life; }
    }

    private class ImpactMark
    {
        public Vector3 Pos;
        public Vector3 Normal;
        public float Life;
        public ImpactMark(Vector3 pos, Vector3 normal, float life) { Pos = pos; Normal = normal; Life = life; }
    }
}