using Raylib_cs;
using System.Numerics;

namespace Game;

public class RenderSystem
{
    private const float MaxDrawDistance = 280.0f;

    private readonly BoundingBox[] _worldMeshBoxes;
    private readonly Vector3[] _worldMeshCenters;
    private readonly float[] _worldMeshRadii;

    public bool ShowDebugAxes { get; set; } = false;
    public int DrawnMeshesLastFrame { get; private set; }
    public int TotalMeshes { get; }

    public RenderSystem(World world)
    {
        TotalMeshes = world.MapModel.MeshCount;
        _worldMeshBoxes = new BoundingBox[TotalMeshes];
        _worldMeshCenters = new Vector3[TotalMeshes];
        _worldMeshRadii = new float[TotalMeshes];

        unsafe
        {
            for (int i = 0; i < TotalMeshes; i++)
            {
                BoundingBox box = Raylib.GetMeshBoundingBox(world.MapModel.Meshes[i]);
                _worldMeshBoxes[i] = box;
                Vector3 center = (box.Min + box.Max) * 0.5f;
                Vector3 extents = (box.Max - box.Min) * 0.5f;
                _worldMeshCenters[i] = center;
                _worldMeshRadii[i] = extents.Length();
            }
        }
    }

    public void RenderFrame(
        Camera3D activeCam,
        bool thirdPerson,
        Player player,
        SkySystem sky,
        World world,
        MapHelper mapHelper,
        TargetSystem targets,
        WeaponSystem weapon,
        CharacterSystem character,
        PostProcessSystem postProcess,
        TouchControls? touch = null)
    {
        Vector3 camForward = Vector3.Normalize(activeCam.Target - activeCam.Position);
        if (camForward.LengthSquared() < 0.0001f)
            camForward = Vector3.UnitZ;

        postProcess.BeginScene();
        sky.Draw(activeCam);

        Raylib.BeginMode3D(activeCam);
        sky.DrawSun3D(activeCam);

        DrawWorldCulled(world, activeCam.Position, camForward);
        Raylib.DrawGrid(32, 1.0f);

        targets.Draw();
        weapon.DrawWorldEffects();

        if (thirdPerson)
        {
            character.Draw(player.Position);
            if (!character.IsUnarmed)
                weapon.DrawThirdPerson(character.GetRightHandWorldMatrix(player.Position), character.BodyYaw);
        }

        if (ShowDebugAxes)
        {
            Raylib.DrawSphere(Vector3.Zero, 0.45f, Color.Yellow);
            Raylib.DrawLine3D(new Vector3(0, -10, 0), new Vector3(0, 45, 0), Color.Yellow);
            Raylib.DrawLine3D(Vector3.Zero, new Vector3(15, 0, 0), Color.Red);
            Raylib.DrawLine3D(Vector3.Zero, new Vector3(0, 15, 0), Color.Green);
            Raylib.DrawLine3D(Vector3.Zero, new Vector3(0, 0, 15), Color.Blue);
        }

        mapHelper.DrawWater(activeCam.Position);
        Raylib.EndMode3D();

        if (!thirdPerson)
            weapon.DrawViewmodel();

        if (weapon.FlashAlpha > 0.01f && !thirdPerson)
            Raylib.DrawRectangle(0, 0, 1280, 720, new Color(255, 210, 120, (int)(weapon.FlashAlpha * 38)));

        DrawHud(thirdPerson, player, targets, weapon, character);
        touch?.Draw();
        postProcess.EndSceneAndDraw(player.SlideEffectIntensity);
    }

    private unsafe void DrawWorldCulled(World world, Vector3 camPos, Vector3 camForward)
    {
        int drawn = 0;
        Model model = world.MapModel;

        for (int i = 0; i < model.MeshCount; i++)
        {
            Vector3 toCenter = _worldMeshCenters[i] - camPos;
            float radius = _worldMeshRadii[i];
            float distSq = toCenter.LengthSquared();
            float maxDist = MaxDrawDistance + radius;

            if (distSq > maxDist * maxDist)
                continue;

            // Frustum culling simples por esfera: descarta malhas totalmente atrás da câmera
            float forwardProj = Vector3.Dot(toCenter, camForward);
            if (forwardProj < -radius - 4.0f)
                continue;

            int matIdx = model.MeshMaterial[i];
            Raylib.DrawMesh(model.Meshes[i], model.Materials[matIdx], model.Transform);
            drawn++;
        }

        DrawnMeshesLastFrame = drawn;
    }

    private void DrawHud(
        bool thirdPerson,
        Player player,
        TargetSystem targets,
        WeaponSystem weapon,
        CharacterSystem character)
    {
        Raylib.DrawRectangle(16, 14, 310, 88, new Color(15, 20, 28, 175));
        Raylib.DrawText($"PONTOS: {targets.Score}", 28, 22, 26, Color.Gold);
        Raylib.DrawText($"FPS: {Raylib.GetFPS()} | CAM: {(thirdPerson ? "3a Pessoa" : "1a Pessoa")}", 28, 52, 16, Color.LightGray);
        Raylib.DrawText($"ANIM: {character.CurrentAnimName}", 28, 74, 16, Color.SkyBlue);

        Raylib.DrawRectangle(1040, 628, 220, 50, new Color(15, 20, 28, 175));
        Raylib.DrawText($"[{weapon.CurrentWeaponSlot}] {weapon.CurrentWeaponName}", 1058, 640, 26, Color.White);
        Raylib.DrawText("R: Vila | V: 1a/3a Pessoa | B: Armado/Base | 1-4: Armas | WASD: Mover | Shift: Correr | C/Ctrl: Slide", 20, 686, 16, Color.RayWhite);

        weapon.DrawCrosshair(640, 360);

        Raylib.DrawText($"POS: X={player.Position.X:F1} Y={player.Position.Y:F1} Z={player.Position.Z:F1}", 20, 112, 18, Color.Yellow);
    }
}
