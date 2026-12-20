using System.Numerics;
using Raylib_cs;

namespace Game;

public class Player
{
    public Vector3 Position { get; set; } = new Vector3(0.0f, 5.5f, -25.5f);
    public Camera3D Camera;

    public bool IsGrounded => _isGrounded;
    public bool IsCrouching => _isCrouching;
    public bool IsSprinting => _isSprinting;
    public bool IsSliding => _isSliding;
    public bool IsMoving => _isMoving;
    public bool IsMovingForward { get; private set; }
    public bool IsMovingBackward { get; private set; }
    public bool IsStrafingLeft { get; private set; }
    public bool IsStrafingRight { get; private set; }
    public float SlideEffectIntensity { get; private set; }

    private const float StandHeight = 1.72f;
    private const float CrouchHeight = 1.00f;
    private const float SlideHeight = 0.72f;
    private const float Radius = 0.42f;

    private const float WalkSpeed = 6.2f;
    private const float SprintSpeed = 10.5f;
    private const float CrouchSpeed = 3.2f;
    private const float Gravity = -18.0f;
    private const float JumpForce = 7.8f;

    private const float NormalFov = 72.0f;
    private const float SprintFov = 78.0f;
    private const float SlideFov = 84.0f;
    private const float AdsFov = 52.0f;

    private float _currentHeight = StandHeight;
    private float _velocityY = 0.0f;
    private bool _isGrounded = true;
    private bool _isCrouching = false;
    private bool _isSprinting = false;
    private bool _isSliding = false;
    private bool _isMoving = false;

    private float _slideTimer = 0.0f;
    private float _slideCooldown = 0.0f;
    private Vector3 _slideDir = Vector3.Zero;

    private float _yaw = 0.0f;
    private float _pitch = 0.0f;
    private bool _lookInitialized = false;

    public Player(Vector3? startPos = null)
    {
        if (startPos.HasValue)
            Position = startPos.Value;

        Camera = new Camera3D
        {
            Position = new Vector3(Position.X, Position.Y + StandHeight, Position.Z),
            Target = new Vector3(Position.X, Position.Y + StandHeight, Position.Z + 1.0f),
            Up = Vector3.UnitY,
            FovY = NormalFov,
            Projection = CameraProjection.Perspective
        };
    }

    public void Update(
        float dt,
        List<BoundingBox> colliders,
        float aimLerp,
        AudioSystem audio,
        bool lockFovForScope = false,
        MapHelper? mapHelper = null,
        TouchControls? touch = null)
    {
        if (dt <= 0.0f) dt = 0.016f;
        dt = MathF.Min(dt, 0.05f);

        UpdateLook(touch);

        if (_slideCooldown > 0.0f)
            _slideCooldown = MathF.Max(0.0f, _slideCooldown - dt);

        Vector3 lookDir = GetLookDirection();
        Vector3 forward = Vector3.Normalize(new Vector3(lookDir.X, 0.0f, lookDir.Z));
        if (forward.LengthSquared() < 0.0001f)
            forward = Vector3.UnitZ;

        // Sistema destro (Raylib +Y para cima): Cross(forward, UnitY) aponta para a direita
        Vector3 right = Vector3.Normalize(Vector3.Cross(forward, Vector3.UnitY));

        bool w = Raylib.IsKeyDown(KeyboardKey.W) || (touch != null && touch.MoveInput.Y > 0.25f);
        bool s = Raylib.IsKeyDown(KeyboardKey.S) || (touch != null && touch.MoveInput.Y < -0.25f);
        bool a = Raylib.IsKeyDown(KeyboardKey.A) || (touch != null && touch.MoveInput.X < -0.25f);
        bool d = Raylib.IsKeyDown(KeyboardKey.D) || (touch != null && touch.MoveInput.X > 0.25f);

        IsMovingForward = w;
        IsMovingBackward = s;
        IsStrafingLeft = a;
        IsStrafingRight = d;

        Vector2 moveInput = touch != null ? touch.MoveInput : Vector2.Zero;
        if (Raylib.IsKeyDown(KeyboardKey.W)) moveInput.Y += 1.0f;
        if (Raylib.IsKeyDown(KeyboardKey.S)) moveInput.Y -= 1.0f;
        if (Raylib.IsKeyDown(KeyboardKey.D)) moveInput.X += 1.0f;
        if (Raylib.IsKeyDown(KeyboardKey.A)) moveInput.X -= 1.0f;

        if (moveInput.LengthSquared() > 1.0f)
            moveInput = Vector2.Normalize(moveInput);

        Vector3 wishDir = forward * moveInput.Y + right * moveInput.X;
        if (wishDir.LengthSquared() > 0.0001f)
            wishDir = Vector3.Normalize(wishDir);

        _isMoving = wishDir.LengthSquared() > 0.001f;

        bool wantsSprint = Raylib.IsKeyDown(KeyboardKey.LeftShift) || Raylib.IsKeyDown(KeyboardKey.RightShift) || (touch != null && touch.WantsSprint);
        bool wantsCrouch = Raylib.IsKeyDown(KeyboardKey.C) || Raylib.IsKeyDown(KeyboardKey.LeftControl) || Raylib.IsKeyDown(KeyboardKey.RightControl) || (touch != null && touch.CrouchHeld);
        bool pressedSlide = Raylib.IsKeyPressed(KeyboardKey.C) || Raylib.IsKeyPressed(KeyboardKey.LeftControl) || Raylib.IsKeyPressed(KeyboardKey.RightControl) || (touch != null && touch.SlidePressed);

        // Slide (correndo + C ou Ctrl no chão)
        if (!_isSliding && _isGrounded && _slideCooldown <= 0.0f && wantsSprint && w && !s && pressedSlide && aimLerp < 0.25f)
        {
            _isSliding = true;
            _slideTimer = 0.68f;
            _slideDir = wishDir.LengthSquared() > 0.001f ? wishDir : forward;
            audio.PlayJump();
        }

        if (_isSliding)
        {
            _slideTimer -= dt;
            SlideEffectIntensity = Math.Clamp(SlideEffectIntensity + dt * 10.0f, 0.0f, 1.0f);
            if (_slideTimer <= 0.0f || Raylib.IsKeyPressed(KeyboardKey.Space))
            {
                _isSliding = false;
                _slideCooldown = 0.32f;
            }
        }
        else
        {
            SlideEffectIntensity = MathF.Max(0.0f, SlideEffectIntensity - dt * 6.0f);
        }

        _isCrouching = !_isSliding && wantsCrouch;
        _isSprinting = !_isSliding && !_isCrouching && wantsSprint && w && !s && aimLerp < 0.35f;

        float targetHeight = _isSliding ? SlideHeight : (_isCrouching ? CrouchHeight : StandHeight);
        _currentHeight = Lerp(_currentHeight, targetHeight, Math.Clamp(dt * 14.0f, 0.0f, 1.0f));

        // Movimento horizontal
        Vector3 moveDelta;
        if (_isSliding)
        {
            float tSlide = Math.Clamp(_slideTimer / 0.68f, 0.0f, 1.0f);
            float slideSpeed = Lerp(SprintSpeed * 0.72f, SprintSpeed * 1.48f, tSlide);
            moveDelta = _slideDir * slideSpeed * dt;
        }
        else
        {
            float speed = _isCrouching ? CrouchSpeed : (_isSprinting ? SprintSpeed : WalkSpeed);
            if (aimLerp > 0.5f) speed *= 0.65f;
            moveDelta = wishDir * speed * dt;
        }

        Vector3 nextPos = Position;

        float tryX = Math.Clamp(nextPos.X + moveDelta.X, -104.0f, 104.0f);
        if (!CollidesHorizontal(tryX, nextPos.Z, nextPos.Y, colliders))
            nextPos.X = tryX;

        float tryZ = Math.Clamp(nextPos.Z + moveDelta.Z, -104.0f, 104.0f);
        if (!CollidesHorizontal(nextPos.X, tryZ, nextPos.Y, colliders))
            nextPos.Z = tryZ;

        if (mapHelper != null)
            nextPos = mapHelper.ResolveHorizontalCollision(nextPos, _currentHeight, Radius);

        // Pulo
        if (_isGrounded && (Raylib.IsKeyPressed(KeyboardKey.Space) || (touch != null && touch.JumpPressed)))
        {
            _velocityY = _isCrouching ? JumpForce * 0.88f : JumpForce;
            _isGrounded = false;
            _isSliding = false;
            audio.PlayJump();
        }

        // Gravidade e colisão vertical (terreno do MapHelper + caixas colidíveis)
        _velocityY += Gravity * dt;
        float nextY = nextPos.Y + _velocityY * dt;
        _isGrounded = false;

        if (mapHelper != null && mapHelper.TryGetGroundY(nextPos.X, nextPos.Z, nextPos.Y, out float groundY))
        {
            if (nextY <= groundY + 0.02f && _velocityY <= 0.0f)
            {
                nextY = groundY;
                _velocityY = 0.0f;
                _isGrounded = true;
            }
        }
        else if (nextY <= 0.0f)
        {
            nextY = 0.0f;
            _velocityY = 0.0f;
            _isGrounded = true;
        }

        if (colliders != null && colliders.Count > 0)
        {
            BoundingBox feetBox = new(
                new Vector3(nextPos.X - Radius, nextY, nextPos.Z - Radius),
                new Vector3(nextPos.X + Radius, nextY + _currentHeight, nextPos.Z + Radius)
            );

            foreach (var c in colliders)
            {
                if (!Raylib.CheckCollisionBoxes(feetBox, c))
                    continue;

                if (_velocityY <= 0.0f && nextPos.Y >= c.Max.Y - 0.35f)
                {
                    nextY = c.Max.Y;
                    _velocityY = 0.0f;
                    _isGrounded = true;
                }
                else if (_velocityY > 0.0f && nextPos.Y + _currentHeight <= c.Min.Y + 0.35f)
                {
                    nextY = c.Min.Y - _currentHeight;
                    _velocityY = 0.0f;
                }
            }
        }

        Position = new Vector3(nextPos.X, nextY, nextPos.Z);

        // Atualiza câmera mantendo inclinação (roll) do slide e FOV suave
        Camera.Position = new Vector3(Position.X, Position.Y + _currentHeight, Position.Z);
        Camera.Target = Camera.Position + lookDir;

        float tilt = SlideEffectIntensity * 0.11f;
        Camera.Up = Vector3.Normalize(new Vector3(tilt, 1.0f, 0.0f));

        if (!lockFovForScope)
        {
            float baseFov = _isSliding ? SlideFov : (_isSprinting ? SprintFov : NormalFov);
            float targetFov = Lerp(baseFov, AdsFov, aimLerp);
            Camera.FovY = Lerp(Camera.FovY, targetFov, Math.Clamp(dt * 10.0f, 0.0f, 1.0f));
        }
    }

    public void SnapToPosition(Vector3 feetPosition)
    {
        Position = feetPosition;
        _velocityY = 0.0f;
        _isGrounded = true;
        _isSliding = false;

        Vector3 lookDir = GetLookDirection();
        Camera.Position = new Vector3(Position.X, Position.Y + _currentHeight, Position.Z);
        Camera.Target = Camera.Position + lookDir;
    }

    private void UpdateLook(TouchControls? touch)
    {
        if (!_lookInitialized)
        {
            Vector3 dir = Camera.Target - Camera.Position;
            if (dir.LengthSquared() > 0.0001f)
            {
                dir = Vector3.Normalize(dir);
                _yaw = MathF.Atan2(dir.X, dir.Z);
                _pitch = MathF.Asin(Math.Clamp(dir.Y, -0.99f, 0.99f));
            }
            _lookInitialized = true;
        }

        if (Raylib.IsCursorHidden())
        {
            Vector2 delta = Raylib.GetMouseDelta();
            const float sensitivity = 0.0022f;
            _yaw -= delta.X * sensitivity;
            _pitch -= delta.Y * sensitivity;
            _pitch = Math.Clamp(_pitch, -1.45f, 1.45f);
        }
        else if (touch != null && touch.LookDelta.LengthSquared() > 0.001f)
        {
            const float touchSensitivity = 0.0045f;
            _yaw -= touch.LookDelta.X * touchSensitivity;
            _pitch -= touch.LookDelta.Y * touchSensitivity;
            _pitch = Math.Clamp(_pitch, -1.45f, 1.45f);
        }
    }

    private Vector3 GetLookDirection()
    {
        float cp = MathF.Cos(_pitch);
        Vector3 dir = new(
            MathF.Sin(_yaw) * cp,
            MathF.Sin(_pitch),
            MathF.Cos(_yaw) * cp
        );
        return dir.LengthSquared() > 0.0001f ? Vector3.Normalize(dir) : Vector3.UnitZ;
    }

    private bool CollidesHorizontal(float x, float z, float feetY, List<BoundingBox>? colliders)
    {
        if (colliders == null || colliders.Count == 0)
            return false;

        BoundingBox box = new(
            new Vector3(x - Radius, feetY + 0.15f, z - Radius),
            new Vector3(x + Radius, feetY + _currentHeight, z + Radius)
        );

        foreach (var c in colliders)
        {
            if (Raylib.CheckCollisionBoxes(box, c))
                return true;
        }
        return false;
    }

    private static float Lerp(float a, float b, float t) => a + (b - a) * t;
}
