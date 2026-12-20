using Raylib_cs;
using System.Numerics;

namespace Game;

public class SkySystem
{
    private readonly Vector3 _sunDir = Vector3.Normalize(new Vector3(0.6f, 0.7f, 0.4f));

    public void Draw(Camera3D camera)
    {
        Raylib.ClearBackground(new Color(135, 185, 225, 255));
    }

    public void DrawSun3D(Camera3D camera)
    {
        Vector3 sunPos = camera.Position + _sunDir * 60.0f;
        Raylib.DrawSphere(sunPos, 4.5f, new Color(255, 245, 200, 140));
        Raylib.DrawSphere(sunPos, 2.2f, new Color(255, 252, 230, 255));
    }
}