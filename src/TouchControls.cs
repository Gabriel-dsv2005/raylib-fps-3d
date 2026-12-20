using Raylib_cs;
using System.Numerics;

namespace Game;

public class TouchControls
{
    public bool Enabled { get; set; } = OperatingSystem.IsAndroid();

    public Vector2 MoveInput { get; private set; }
    public Vector2 LookDelta { get; private set; }
    public bool WantsSprint { get; private set; }
    public bool JumpPressed { get; private set; }
    public bool SlidePressed { get; private set; }
    public bool CrouchHeld { get; private set; }
    public bool FireHeld { get; private set; }
    public bool FirePressed { get; private set; }
    public bool AimHeld { get; private set; }
    public bool NextWeaponPressed { get; private set; }
    public bool ToggleCamPressed { get; private set; }

    private int _moveTouchId = -1;
    private int _lookTouchId = -1;
    private Vector2 _lastLookPos;
    private bool _prevFireHeld = false;
    private bool _prevJumpHeld = false;
    private bool _prevSlideHeld = false;
    private bool _prevWeaponHeld = false;
    private bool _prevCamHeld = false;

    public void Update()
    {
        int count = Raylib.GetTouchPointCount();
        if (count > 0) Enabled = true;

        MoveInput = Vector2.Zero;
        LookDelta = Vector2.Zero;
        WantsSprint = false;
        CrouchHeld = false;
        FireHeld = false;
        AimHeld = false;

        if (!Enabled) return;

        int sw = Raylib.GetScreenWidth();
        int sh = Raylib.GetScreenHeight();

        Vector2 joyCenter = new(140f, sh - 140f);
        float joyRadius = 85f;

        Vector2 btnFireCenter = new(sw - 120f, sh - 150f);
        Vector2 btnAimCenter = new(sw - 230f, sh - 105f);
        Vector2 btnJumpCenter = new(sw - 115f, sh - 265f);
        Vector2 btnSlideCenter = new(sw - 220f, sh - 215f);
        Vector2 btnWeaponCenter = new(sw - 95f, 95f);
        Vector2 btnCamCenter = new(sw - 200f, 95f);

        bool jumpHeld = false;
        bool slideHeld = false;
        bool weaponHeld = false;
        bool camHeld = false;

        bool moveTouchActive = false;
        bool lookTouchActive = false;

        for (int i = 0; i < count; i++)
        {
            int id = Raylib.GetTouchPointId(i);
            Vector2 pos = Raylib.GetTouchPosition(i);

            if (Vector2.Distance(pos, btnFireCenter) <= 52f) { FireHeld = true; continue; }
            if (Vector2.Distance(pos, btnAimCenter) <= 42f) { AimHeld = true; continue; }
            if (Vector2.Distance(pos, btnJumpCenter) <= 40f) { jumpHeld = true; continue; }
            if (Vector2.Distance(pos, btnSlideCenter) <= 40f) { slideHeld = true; continue; }
            if (Vector2.Distance(pos, btnWeaponCenter) <= 36f) { weaponHeld = true; continue; }
            if (Vector2.Distance(pos, btnCamCenter) <= 36f) { camHeld = true; continue; }

            // Lado esquerdo: joystick virtual
            if (pos.X < sw * 0.45f && (_moveTouchId == -1 || _moveTouchId == id))
            {
                _moveTouchId = id;
                moveTouchActive = true;
                Vector2 diff = pos - joyCenter;
                float len = diff.Length();
                if (len > 8f)
                {
                    Vector2 dir = diff / MathF.Max(len, joyRadius);
                    if (dir.LengthSquared() > 1f) dir = Vector2.Normalize(dir);
                    MoveInput = new Vector2(dir.X, -dir.Y);
                    WantsSprint = len > joyRadius * 0.78f && MoveInput.Y > 0.35f;
                }
            }
            // Lado direito: câmera
            else if (pos.X >= sw * 0.45f && (_lookTouchId == -1 || _lookTouchId == id))
            {
                if (_lookTouchId == id)
                    LookDelta += pos - _lastLookPos;
                _lookTouchId = id;
                _lastLookPos = pos;
                lookTouchActive = true;
            }
        }

        if (!moveTouchActive) _moveTouchId = -1;
        if (!lookTouchActive) _lookTouchId = -1;

        CrouchHeld = slideHeld;
        FirePressed = FireHeld && !_prevFireHeld;
        JumpPressed = jumpHeld && !_prevJumpHeld;
        SlidePressed = slideHeld && !_prevSlideHeld;
        NextWeaponPressed = weaponHeld && !_prevWeaponHeld;
        ToggleCamPressed = camHeld && !_prevCamHeld;

        _prevFireHeld = FireHeld;
        _prevJumpHeld = jumpHeld;
        _prevSlideHeld = slideHeld;
        _prevWeaponHeld = weaponHeld;
        _prevCamHeld = camHeld;
    }

    public void Draw()
    {
        if (!Enabled) return;

        int sw = Raylib.GetScreenWidth();
        int sh = Raylib.GetScreenHeight();

        Vector2 joyCenter = new(140f, sh - 140f);
        Raylib.DrawCircleV(joyCenter, 85f, new Color(20, 28, 38, 110));
        Raylib.DrawCircleLines((int)joyCenter.X, (int)joyCenter.Y, 85f, new Color(255, 255, 255, 130));
        Vector2 knob = joyCenter + new Vector2(MoveInput.X, -MoveInput.Y) * 55f;
        Raylib.DrawCircleV(knob, 28f, new Color(255, 255, 255, 160));

        DrawButton(new Vector2(sw - 120f, sh - 150f), 48f, "TIRO", FireHeld);
        DrawButton(new Vector2(sw - 230f, sh - 105f), 38f, "MIRA", AimHeld);
        DrawButton(new Vector2(sw - 115f, sh - 265f), 36f, "PULO", false);
        DrawButton(new Vector2(sw - 220f, sh - 215f), 36f, "SLIDE", CrouchHeld);
        DrawButton(new Vector2(sw - 95f, 95f), 32f, "ARMA", false);
        DrawButton(new Vector2(sw - 200f, 95f), 32f, "CAM", false);
    }

    private static void DrawButton(Vector2 center, float radius, string label, bool active)
    {
        Color bg = active ? new Color(255, 180, 50, 175) : new Color(20, 28, 38, 125);
        Raylib.DrawCircleV(center, radius, bg);
        Raylib.DrawCircleLines((int)center.X, (int)center.Y, radius, new Color(255, 255, 255, 150));
        int tw = Raylib.MeasureText(label, 14);
        Raylib.DrawText(label, (int)(center.X - tw * 0.5f), (int)(center.Y - 7), 14, Color.White);
    }
}
