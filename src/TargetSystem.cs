using Raylib_cs;
using System.Numerics;

namespace Game;

public class TargetSystem
{
    public int Score { get; private set; }
    private readonly List<Target> _targets = new();
    private readonly List<Particle> _particles = new();
    private readonly Random _rng = new();

    public TargetSystem()
    {
        for (int i = 0; i < 6; i++)
            SpawnTarget();
    }

    private void SpawnTarget()
    {
        Vector3 pos = new(
            _rng.Next(-11, 12),
            (float)(_rng.NextDouble() * 2.2 + 1.1),
            _rng.Next(-11, 12)
        );
        _targets.Add(new Target(pos, 0.55f, (float)_rng.NextDouble() * 6.28f));
    }

    public bool CheckHit(Ray ray, AudioSystem audio)
    {
        for (int i = 0; i < _targets.Count; i++)
        {
            var t = _targets[i];
            RayCollision hit = Raylib.GetRayCollisionSphere(ray, t.Pos, t.Radius);
            if (hit.Hit)
            {
                Score += 100;
                audio.PlayImpact();
                SpawnExplosion(t.Pos);
                _targets.RemoveAt(i);
                SpawnTarget();
                return true;
            }
        }
        return false;
    }

    private void SpawnExplosion(Vector3 origin)
    {
        for (int i = 0; i < 18; i++)
        {
            Vector3 vel = new(
                ((float)_rng.NextDouble() * 2 - 1) * 7.0f,
                ((float)_rng.NextDouble() * 1.5f + 0.5f) * 6.0f,
                ((float)_rng.NextDouble() * 2 - 1) * 7.0f
            );
            Color col = i % 2 == 0 ? Color.Orange : Color.Gold;
            _particles.Add(new Particle(origin, vel, col, 0.55f));
        }
    }

    public void Update(float dt)
    {
        float time = (float)Raylib.GetTime();
        foreach (var t in _targets)
        {
            t.CurrentY = t.Pos.Y + MathF.Sin(time * 2.2f + t.Phase) * 0.25f;
        }

        for (int i = _particles.Count - 1; i >= 0; i--)
        {
            var p = _particles[i];
            p.Vel.Y -= 14.0f * dt;
            p.Pos += p.Vel * dt;
            p.Life -= dt;
            if (p.Life <= 0) _particles.RemoveAt(i);
        }
    }

    public void Draw()
    {
        foreach (var t in _targets)
        {
            Vector3 drawPos = new(t.Pos.X, t.CurrentY, t.Pos.Z);
            t.Pos = drawPos;
            Raylib.DrawSphere(drawPos, t.Radius, new Color(225, 55, 55, 255));
            Raylib.DrawSphereWires(drawPos, t.Radius + 0.04f, 8, 8, Color.White);
        }

        foreach (var p in _particles)
        {
            float size = Math.Clamp(p.Life * 0.22f, 0.02f, 0.14f);
            Raylib.DrawCube(p.Pos, size, size, size, p.Color);
        }
    }

    private class Target
    {
        public Vector3 Pos;
        public float Radius;
        public float Phase;
        public float CurrentY;
        public Target(Vector3 pos, float radius, float phase) { Pos = pos; Radius = radius; Phase = phase; CurrentY = pos.Y; }
    }

    private class Particle
    {
        public Vector3 Pos;
        public Vector3 Vel;
        public Color Color;
        public float Life;
        public Particle(Vector3 pos, Vector3 vel, Color color, float life) { Pos = pos; Vel = vel; Color = color; Life = life; }
    }
}