import wave, struct, math, random, os

SR = 44100
os.makedirs("assets/sounds", exist_ok=True)

def save(path, samples):
    with wave.open(path, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        data = bytearray()
        for s in samples:
            s = max(-1.0, min(1.0, s))
            data += struct.pack("<h", int(s * 32767))
        wf.writeframes(data)

# Sniper (tiro bem pesado com eco longo)
samples = []
lp = 0.0
for i in range(int(SR * 0.85)):
    t = i / SR
    noise = random.uniform(-1, 1)
    lp += (0.5 * math.exp(-t * 8.0) + 0.03) * (noise - lp)
    crack = lp * math.exp(-t * 10.0) * 2.5
    punch = math.sin(2 * math.pi * (120 * math.exp(-t * 18) + 32) * t) * math.exp(-t * 9.0) * 1.1
    samples.append(crack + punch + noise * math.exp(-t * 3.8) * 0.16)
save("assets/sounds/sniper_shot.wav", samples)

# Pistola (estalo seco e rápido)
samples = []
lp = 0.0
for i in range(int(SR * 0.22)):
    t = i / SR
    noise = random.uniform(-1, 1)
    lp += (0.65 * math.exp(-t * 25.0) + 0.10) * (noise - lp)
    punch = math.sin(2 * math.pi * (210 * math.exp(-t * 40) + 70) * t) * math.exp(-t * 24.0) * 0.7
    samples.append(lp * math.exp(-t * 26.0) * 1.9 + punch)
save("assets/sounds/pistol_shot.wav", samples)
print("Sons extras gerados!")