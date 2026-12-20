using Game;
using Raylib_cs;
using System.Numerics;

Raylib.InitWindow(1280, 720, "Meu Jogo 3D - Mixamo & Animacoes");
Raylib.SetTargetFPS(60);
Raylib.DisableCursor();

AudioSystem audio = new();
SkySystem sky = new();
World world = new();
Player player = new();
TargetSystem targets = new();
WeaponSystem weapon = new(world.LightShader);
CharacterSystem character = new(world.LightShader);
PostProcessSystem postProcess = new(1280, 720);
RenderSystem renderer = new(world);
TouchControls touch = new();

bool thirdPerson = false;
using var mapHelper = new MapHelper();
bool mapSpawned = false;

while (!Raylib.WindowShouldClose())
{
    float dt = Raylib.GetFrameTime();

    touch.Update();

    if (Raylib.IsKeyPressed(KeyboardKey.V) || touch.ToggleCamPressed)
        thirdPerson = !thirdPerson;
    if (Raylib.IsKeyPressed(KeyboardKey.F3))
        renderer.ShowDebugAxes = !renderer.ShowDebugAxes;

    world.Colliders.Clear();

    if (!mapSpawned || Raylib.IsKeyPressed(KeyboardKey.R))
    {
        player.SnapToPosition(mapHelper.SpawnFeet);
        mapSpawned = true;
    }

    player.Update(dt, world.Colliders, weapon.AimLerp, audio, weapon.IsSniperScoped, mapHelper, touch);

    Vector3 ld = Vector3.Normalize(player.Camera.Target - player.Camera.Position);
    if (ld.LengthSquared() < 0.0001f) ld = Vector3.UnitZ;

    Camera3D activeCam = player.Camera;
    if (thirdPerson)
    {
        Vector3 right = Vector3.Cross(ld, Vector3.UnitY);
        right = right.LengthSquared() > 0.0001f ? Vector3.Normalize(right) : Vector3.UnitX;

        float camDist = 3.1f - weapon.AimLerp * 1.3f;
        float shoulderOffset = 0.55f - weapon.AimLerp * 0.10f;
        float heightOffset = player.IsCrouching ? 1.15f : 1.55f;

        Vector3 pivot = player.Position + new Vector3(0f, heightOffset, 0f) + right * shoulderOffset;
        activeCam.Position = pivot - ld * camDist;
        activeCam.Target = pivot + ld * 60.0f;
        activeCam.Up = Vector3.UnitY;
    }

    world.UpdateLightView(activeCam.Position);
    targets.Update(dt);
    weapon.Update(dt, player, world, targets, audio, thirdPerson ? activeCam : null, touch);

    float camYaw = MathF.Atan2(ld.X, ld.Z) * (180.0f / MathF.PI);
    character.Update(dt, player, camYaw, weapon.CurrentWeaponSlot);

    renderer.RenderFrame(
        activeCam,
        thirdPerson,
        player,
        sky,
        world,
        mapHelper,
        targets,
        weapon,
        character,
        postProcess,
        touch);
}

postProcess.Dispose();
character.Dispose();
weapon.Dispose();
world.Dispose();
audio.Dispose();
Raylib.CloseWindow();
