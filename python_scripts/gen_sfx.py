import wave, struct, math, random, os

SAMPLE_RATE = 44100
os.makedirs("assets/sounds", exist_ok=True)

def save_wav(path, samples):
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)      # Mono
        wf.setsampwidth(2)      # 16-bit
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            s = max(-1.0, min(1.0, s))
            frames += struct.pack("<h", int(s * 32767))
        wf.writeframes(frames)
    print(f"Gerado: {path} ({len(samples)/SAMPLE_RATE:.2f}s)")

# 1. Tiro de AK-47 (estalo agudo + grave forte + cauda de eco)
def gen_ak47_shot():
    duration = 0.38
    n = int(SAMPLE_RATE * duration)
    samples = []
    lp = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        # Ruído filtrado (pólvora/estalo)
        noise = random.uniform(-1.0, 1.0)
        alpha = 0.45 * math.exp(-t * 14.0) + 0.06
        lp = lp + alpha * (noise - lp)
        crack = lp * math.exp(-t * 18.0) * 2.2

        # Punch grave (corpo do tiro)
        freq = 150.0 * math.exp(-t * 28.0) + 42.0
        punch = math.sin(2.0 * math.pi * freq * t) * math.exp(-t * 16.0) * 0.9

        # Eco curto
        tail = noise * math.exp(-t * 7.5) * 0.14
        samples.append(crack + punch + tail)
    save_wav("assets/sounds/ak47_shot.wav", samples)

# 2. Pulo
def gen_jump():
    duration = 0.16
    n = int(SAMPLE_RATE * duration)
    samples = []
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 180.0 + 360.0 * (t / duration)
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = math.sin(math.pi * (t / duration))
        samples.append(math.sin(phase) * env * 0.45)
    save_wav("assets/sounds/jump.wav", samples)

# 3. Impacto da bala (ricochete / batida seca)
def gen_bullet_impact():
    duration = 0.14
    n = int(SAMPLE_RATE * duration)
    samples = []
    for i in range(n):
        t = i / SAMPLE_RATE
        noise = random.uniform(-1.0, 1.0) * math.exp(-t * 35.0) * 0.7
        ring = math.sin(2.0 * math.pi * 1250.0 * t) * math.exp(-t * 40.0) * 0.25
        samples.append(noise + ring)
    save_wav("assets/sounds/bullet_impact.wav", samples)

gen_ak47_shot()
gen_jump()
gen_bullet_impact()