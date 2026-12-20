using Raylib_cs;

namespace Game;

public class PostProcessSystem
{
    private RenderTexture2D _target;
    private Shader _shader;
    private readonly int _intensityLoc;
    private readonly int _timeLoc;

    public PostProcessSystem(int width, int height)
    {
        _target = Raylib.LoadRenderTexture(width, height);
        _shader = Raylib.LoadShader(null, "assets/shaders/slide_post.fs");
        _intensityLoc = Raylib.GetShaderLocation(_shader, "slideIntensity");
        _timeLoc = Raylib.GetShaderLocation(_shader, "time");
    }

    public void BeginScene()
    {
        Raylib.BeginTextureMode(_target);
    }

    public void EndSceneAndDraw(float slideIntensity)
    {
        Raylib.EndTextureMode();

        Raylib.SetShaderValue(_shader, _intensityLoc, slideIntensity, ShaderUniformDataType.Float);
        Raylib.SetShaderValue(_shader, _timeLoc, (float)Raylib.GetTime(), ShaderUniformDataType.Float);

        Raylib.BeginDrawing();
        Raylib.ClearBackground(Color.Black);

        Raylib.BeginShaderMode(_shader);
        // RenderTexture no OpenGL vem invertido no eixo Y, então usamos altura negativa
        Rectangle src = new(0, 0, _target.Texture.Width, -_target.Texture.Height);
        Rectangle dst = new(0, 0, Raylib.GetScreenWidth(), Raylib.GetScreenHeight());
        Raylib.DrawTexturePro(_target.Texture, src, dst, System.Numerics.Vector2.Zero, 0.0f, Color.White);
        Raylib.EndShaderMode();

        Raylib.EndDrawing();
    }

    public void Dispose()
    {
        Raylib.UnloadRenderTexture(_target);
        Raylib.UnloadShader(_shader);
    }
}