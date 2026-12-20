using Raylib_cs;
using System.Numerics;

namespace Game;

public class World
{
    public Shader LightShader { get; private set; }
    public Model MapModel { get; private set; }
    public List<BoundingBox> Colliders { get; } = new();

    private readonly int _viewPosLoc;

    public World()
    {
        LightShader = Raylib.LoadShader("assets/shaders/lighting.vs", "assets/shaders/lighting.fs");

        int lightDirLoc = Raylib.GetShaderLocation(LightShader, "lightDir");
        int lightColorLoc = Raylib.GetShaderLocation(LightShader, "lightColor");
        int ambientLoc = Raylib.GetShaderLocation(LightShader, "ambient");
        int fogColorLoc = Raylib.GetShaderLocation(LightShader, "fogColor");
        _viewPosLoc = Raylib.GetShaderLocation(LightShader, "viewPos");

        Vector3 lightDir = Vector3.Normalize(new Vector3(-0.6f, -0.7f, -0.4f));
        Vector4 lightColor = new Vector4(1.0f, 0.95f, 0.85f, 1.0f);
        Vector4 ambientColor = new Vector4(0.30f, 0.34f, 0.42f, 1.0f);
        Vector3 fogColor = new Vector3(0.72f, 0.82f, 0.90f);

        Raylib.SetShaderValue(LightShader, lightDirLoc, lightDir, ShaderUniformDataType.Vec3);
        Raylib.SetShaderValue(LightShader, lightColorLoc, lightColor, ShaderUniformDataType.Vec4);
        Raylib.SetShaderValue(LightShader, ambientLoc, ambientColor, ShaderUniformDataType.Vec4);
        Raylib.SetShaderValue(LightShader, fogColorLoc, fogColor, ShaderUniformDataType.Vec3);

        MapModel = Raylib.LoadModel("assets/models/mapa.glb");

        unsafe
        {
            for (int i = 0; i < MapModel.MaterialCount; i++)
                MapModel.Materials[i].Shader = LightShader;

            for (int i = 0; i < MapModel.MeshCount; i++)
            {
                BoundingBox box = Raylib.GetMeshBoundingBox(MapModel.Meshes[i]);
                float sizeX = box.Max.X - box.Min.X;
                float sizeZ = box.Max.Z - box.Min.Z;
                if (box.Max.Y <= 0.15f && sizeX > 20.0f && sizeZ > 20.0f)
                    continue;

                Colliders.Add(box);
            }
        }
    }

    public void UpdateLightView(Vector3 viewPos)
    {
        Raylib.SetShaderValue(LightShader, _viewPosLoc, viewPos, ShaderUniformDataType.Vec3);
    }

    public void Draw()
    {
        Raylib.DrawModel(MapModel, Vector3.Zero, 1.0f, Color.White);
        // Grade sutil sobre o chão para sensação de velocidade e profundidade
        Raylib.DrawGrid(32, 1.0f);
    }

    public RayCollision Raycast(Ray ray)
    {
        RayCollision closest = new RayCollision { Hit = false, Distance = float.MaxValue };
        unsafe
        {
            for (int i = 0; i < MapModel.MeshCount; i++)
            {
                RayCollision hit = Raylib.GetRayCollisionMesh(ray, MapModel.Meshes[i], MapModel.Transform);
                if (hit.Hit && hit.Distance < closest.Distance && hit.Distance > 0.2f)
                    closest = hit;
            }
        }
        return closest;
    }

    public void Dispose()
    {
        Raylib.UnloadModel(MapModel);
        Raylib.UnloadShader(LightShader);
    }
}