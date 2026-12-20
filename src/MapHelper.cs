using Raylib_cs;
using System.Globalization;
using System.Numerics;

namespace Game;

public class MapHelper : IDisposable
{
    public Vector3 SpawnFeet { get; private set; } = new(0f, 5.5f, -25.5f);
    public float WaterLevel { get; private set; } = 0f;

    private Model _collisionModel;
    private bool _hasCollisionModel = false;
    private BoundingBox[] _meshBoxes = Array.Empty<BoundingBox>();

    private Model _waterModel;
    private bool _hasWaterModel = false;
    private Shader _waterShader;
    private bool _hasWaterShader = false;
    private int _uTimeLoc = -1;
    private int _uViewPosLoc = -1;
    private int _uSunDirLoc = -1;

    private float _lastX = float.NaN;
    private float _lastZ = float.NaN;
    private float _lastGroundY = 0f;

    private readonly struct HouseCollider
    {
        public readonly float X;
        public readonly float Z;
        public readonly float HalfW;
        public readonly float HalfD;
        public readonly float CosR;
        public readonly float SinR;

        public HouseCollider(float x, float z, float w, float d, float rotDeg)
        {
            X = x;
            Z = z;
            HalfW = w * 0.5f;
            HalfD = d * 0.5f;
            float rad = rotDeg * (MathF.PI / 180.0f);
            CosR = MathF.Cos(rad);
            SinR = MathF.Sin(rad);
        }
    }

    private readonly List<HouseCollider> _houses = new();

    public MapHelper(
        string infoPath = "assets/models/mapa_info.txt",
        string mapPath = "assets/models/mapa.glb",
        string waterPath = "assets/models/mapa_agua.glb")
    {
        LoadInfo(infoPath);

        if (File.Exists(mapPath))
        {
            _collisionModel = Raylib.LoadModel(mapPath);
            _hasCollisionModel = _collisionModel.MeshCount > 0;
            BuildMeshBoxes();

            if (TryGetGroundY(SpawnFeet.X, SpawnFeet.Z, 80f, out float startY))
                SpawnFeet = new Vector3(SpawnFeet.X, startY, SpawnFeet.Z);
        }

        if (File.Exists(waterPath))
        {
            _waterModel = Raylib.LoadModel(waterPath);
            _hasWaterModel = _waterModel.MeshCount > 0;

            if (_hasWaterModel && File.Exists("assets/shaders/water.vs") && File.Exists("assets/shaders/water.fs"))
            {
                _waterShader = Raylib.LoadShader("assets/shaders/water.vs", "assets/shaders/water.fs");
                if (_waterShader.Id > 0)
                {
                    _hasWaterShader = true;
                    _uTimeLoc = Raylib.GetShaderLocation(_waterShader, "uTime");
                    _uViewPosLoc = Raylib.GetShaderLocation(_waterShader, "uViewPos");
                    _uSunDirLoc = Raylib.GetShaderLocation(_waterShader, "uSunDir");

                    unsafe
                    {
                        for (int i = 0; i < _waterModel.MaterialCount; i++)
                            _waterModel.Materials[i].Shader = _waterShader;
                    }
                }
            }
        }
    }

    private void LoadInfo(string infoPath)
    {
        if (!File.Exists(infoPath)) return;
        foreach (string raw in File.ReadAllLines(infoPath))
        {
            string line = raw.Trim();
            if (line.StartsWith("SPAWN_RAYLIB=", StringComparison.OrdinalIgnoreCase))
            {
                string[] parts = line.Substring("SPAWN_RAYLIB=".Length).Split(',');
                if (parts.Length >= 3 &&
                    float.TryParse(parts[0], NumberStyles.Float, CultureInfo.InvariantCulture, out float sx) &&
                    float.TryParse(parts[1], NumberStyles.Float, CultureInfo.InvariantCulture, out float sy) &&
                    float.TryParse(parts[2], NumberStyles.Float, CultureInfo.InvariantCulture, out float sz))
                {
                    SpawnFeet = new Vector3(sx, sy, sz);
                }
            }
            else if (line.StartsWith("WATER_LEVEL_Y=", StringComparison.OrdinalIgnoreCase))
            {
                if (float.TryParse(line.Substring("WATER_LEVEL_Y=".Length), NumberStyles.Float, CultureInfo.InvariantCulture, out float wl))
                    WaterLevel = wl;
            }
            else if (line.StartsWith("HOUSE_", StringComparison.OrdinalIgnoreCase))
            {
                int eqIdx = line.IndexOf('=');
                if (eqIdx > 0)
                {
                    string[] parts = line.Substring(eqIdx + 1).Split(',');
                    if (parts.Length >= 6 &&
                        float.TryParse(parts[0], NumberStyles.Float, CultureInfo.InvariantCulture, out float hx) &&
                        float.TryParse(parts[2], NumberStyles.Float, CultureInfo.InvariantCulture, out float hz) &&
                        float.TryParse(parts[3], NumberStyles.Float, CultureInfo.InvariantCulture, out float rotDeg))
                    {
                        (float w, float d) = GetHouseFootprint(parts[4].Trim(), parts[5].Trim());
                        _houses.Add(new HouseCollider(hx, hz, w, d, rotDeg));
                    }
                }
            }
        }
    }

    private static (float w, float d) GetHouseFootprint(string wall, string roof)
    {
        if (wall == "Wall_Cream" && roof == "Roof_Terracotta") return (7.6f, 6.2f);
        if (wall == "Wall_Beige" && roof == "Roof_Slate") return (8.4f, 6.6f);
        if (wall == "Wood" && roof == "Roof_Brown") return (6.4f, 5.4f);
        if (wall == "Wall_Sage" && roof == "Roof_Slate") return (7.2f, 5.8f);
        if (wall == "Wall_Cream" && roof == "Roof_Brown") return (9.0f, 6.8f);
        if (wall == "Wood" && roof == "Roof_Terracotta") return (6.0f, 5.2f);
        return (7.5f, 6.0f);
    }

    private void BuildMeshBoxes()
    {
        if (!_hasCollisionModel) return;
        _meshBoxes = new BoundingBox[_collisionModel.MeshCount];
        unsafe
        {
            for (int i = 0; i < _collisionModel.MeshCount; i++)
            {
                BoundingBox local = Raylib.GetMeshBoundingBox(_collisionModel.Meshes[i]);
                _meshBoxes[i] = TransformBox(local, _collisionModel.Transform);
            }
        }
    }

    private static BoundingBox TransformBox(BoundingBox b, Matrix4x4 m)
    {
        Vector3[] corners =
        {
            new(b.Min.X, b.Min.Y, b.Min.Z),
            new(b.Max.X, b.Min.Y, b.Min.Z),
            new(b.Min.X, b.Max.Y, b.Min.Z),
            new(b.Max.X, b.Max.Y, b.Min.Z),
            new(b.Min.X, b.Min.Y, b.Max.Z),
            new(b.Max.X, b.Min.Y, b.Max.Z),
            new(b.Min.X, b.Max.Y, b.Max.Z),
            new(b.Max.X, b.Max.Y, b.Max.Z),
        };
        Vector3 min = new(float.MaxValue);
        Vector3 max = new(float.MinValue);
        foreach (var c in corners)
        {
            Vector3 t = Vector3.Transform(c, m);
            min = Vector3.Min(min, t);
            max = Vector3.Max(max, t);
        }
        return new BoundingBox { Min = min, Max = max };
    }

    public static int CleanColliders(List<BoundingBox>? colliders)
    {
        if (colliders == null) return 0;
        return colliders.RemoveAll(b =>
            (b.Max.X - b.Min.X) > 35f ||
            (b.Max.Z - b.Min.Z) > 35f);
    }

    public void KeepOutOfMapBounds(ref float x, ref float z)
    {
        x = Math.Clamp(x, -104f, 104f);
        z = Math.Clamp(z, -104f, 104f);
    }

    public bool TryGetGroundY(float x, float z, float refFeetY, out float groundY)
    {
        if (!_hasCollisionModel)
        {
            groundY = refFeetY;
            return false;
        }

        if (!float.IsNaN(_lastX) &&
            MathF.Abs(x - _lastX) < 0.04f &&
            MathF.Abs(z - _lastZ) < 0.04f &&
            MathF.Abs(refFeetY - _lastGroundY) < 2.2f)
        {
            groundY = _lastGroundY;
            return true;
        }

        float castTop = MathF.Max(refFeetY + 0.8f, 90f);
        Ray ray = new()
        {
            Position = new Vector3(x, castTop, z),
            Direction = new Vector3(0f, -1f, 0f)
        };

        float bestBelow = float.MinValue;
        bool foundBelow = false;

        unsafe
        {
            for (int i = 0; i < _collisionModel.MeshCount; i++)
            {
                BoundingBox box = _meshBoxes[i];
                if (x < box.Min.X - 0.1f || x > box.Max.X + 0.1f ||
                    z < box.Min.Z - 0.1f || z > box.Max.Z + 0.1f)
                    continue;

                RayCollision hit = Raylib.GetRayCollisionMesh(ray, _collisionModel.Meshes[i], _collisionModel.Transform);
                if (!hit.Hit || hit.Normal.Y < 0.45f)
                    continue;

                float hy = hit.Point.Y;
                if (hy <= refFeetY + 0.55f)
                {
                    if (!foundBelow || hy > bestBelow)
                    {
                        bestBelow = hy;
                        foundBelow = true;
                    }
                }
            }
        }

        if (foundBelow) groundY = bestBelow;
        else
        {
            groundY = refFeetY;
            return false;
        }

        _lastX = x;
        _lastZ = z;
        _lastGroundY = groundY;
        return true;
    }

    public Vector3 ResolveHorizontalCollision(Vector3 feetPos, float height, float radius)
    {
        float pad = radius + 0.12f;

        foreach (var h in _houses)
        {
            float dx = feetPos.X - h.X;
            float dz = feetPos.Z - h.Z;

            // Converte para o espaço local da casa (invertendo rot_z do Blender -> Raylib)
            float lx = dx * h.CosR - dz * h.SinR;
            float ly = -dx * h.SinR - dz * h.CosR;

            float clampedX = Math.Clamp(lx, -h.HalfW, h.HalfW);
            float clampedY = Math.Clamp(ly, -h.HalfD, h.HalfD);

            float diffX = lx - clampedX;
            float diffY = ly - clampedY;
            float distSq = diffX * diffX + diffY * diffY;

            if (distSq < pad * pad)
            {
                if (distSq > 0.00001f)
                {
                    float dist = MathF.Sqrt(distSq);
                    float push = pad - dist;
                    lx += (diffX / dist) * push;
                    ly += (diffY / dist) * push;
                }
                else
                {
                    // Dentro da casa: empurra pela borda mais próxima
                    float penX = h.HalfW - MathF.Abs(lx);
                    float penY = h.HalfD - MathF.Abs(ly);
                    if (penX < penY)
                        lx = (lx >= 0f ? 1f : -1f) * (h.HalfW + pad);
                    else
                        ly = (ly >= 0f ? 1f : -1f) * (h.HalfD + pad);
                }

                feetPos.X = h.X + (lx * h.CosR - ly * h.SinR);
                feetPos.Z = h.Z - (lx * h.SinR + ly * h.CosR);
            }
        }

        KeepOutOfMapBounds(ref feetPos.X, ref feetPos.Z);
        return feetPos;
    }

    public void DrawTerrain()
    {
        if (_hasCollisionModel) Raylib.DrawModel(_collisionModel, Vector3.Zero, 1.0f, Color.White);
    }

    public void DrawWater(Vector3 viewPos)
    {
        if (!_hasWaterModel) return;

        if (_hasWaterShader && _waterShader.Id > 0)
        {
            float t = (float)Raylib.GetTime();
            Vector3 sunDir = Vector3.Normalize(new Vector3(0.45f, 0.72f, 0.52f));
            if (_uTimeLoc >= 0) Raylib.SetShaderValue(_waterShader, _uTimeLoc, t, ShaderUniformDataType.Float);
            if (_uViewPosLoc >= 0) Raylib.SetShaderValue(_waterShader, _uViewPosLoc, viewPos, ShaderUniformDataType.Vec3);
            if (_uSunDirLoc >= 0) Raylib.SetShaderValue(_waterShader, _uSunDirLoc, sunDir, ShaderUniformDataType.Vec3);
        }

        Raylib.BeginBlendMode(BlendMode.Alpha);
        Color tint = _hasWaterShader ? Color.White : new Color((byte)25, (byte)115, (byte)150, (byte)175);
        Raylib.DrawModel(_waterModel, Vector3.Zero, 1.0f, tint);
        Raylib.EndBlendMode();
    }

    public void Dispose()
    {
        if (_hasWaterShader && _waterShader.Id > 0) Raylib.UnloadShader(_waterShader);
        if (_hasWaterModel) Raylib.UnloadModel(_waterModel);
        if (_hasCollisionModel) Raylib.UnloadModel(_collisionModel);
    }
}