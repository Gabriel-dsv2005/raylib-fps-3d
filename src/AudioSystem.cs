using Raylib_cs;

namespace Game;

public class AudioSystem
{
    public Sound Shot { get; private set; }
    public Sound SniperShot { get; private set; }
    public Sound PistolShot { get; private set; }
    public Sound Jump { get; private set; }
    public Sound Impact { get; private set; }

    public AudioSystem()
    {
        Raylib.InitAudioDevice();
        Shot = Raylib.LoadSound("assets/sounds/ak47_shot.wav");
        SniperShot = Raylib.LoadSound("assets/sounds/sniper_shot.wav");
        PistolShot = Raylib.LoadSound("assets/sounds/pistol_shot.wav");
        Jump = Raylib.LoadSound("assets/sounds/jump.wav");
        Impact = Raylib.LoadSound("assets/sounds/bullet_impact.wav");
    }

    public void PlayShot() => Raylib.PlaySound(Shot);
    public void PlaySniper() => Raylib.PlaySound(SniperShot);
    public void PlayPistol() => Raylib.PlaySound(PistolShot);
    public void PlayJump() => Raylib.PlaySound(Jump);
    public void PlayImpact() => Raylib.PlaySound(Impact);

    public void Dispose()
    {
        Raylib.UnloadSound(Shot);
        Raylib.UnloadSound(SniperShot);
        Raylib.UnloadSound(PistolShot);
        Raylib.UnloadSound(Jump);
        Raylib.UnloadSound(Impact);
        Raylib.CloseAudioDevice();
    }
}