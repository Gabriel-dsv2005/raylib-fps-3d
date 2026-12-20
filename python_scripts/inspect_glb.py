import struct, json

path = r"assets/models/homen.glb"
out_txt = r"assets/models/homen_anims.txt"

with open(path, "rb") as f:
    magic, version, length = struct.unpack("<III", f.read(12))
    chunk_len, chunk_type = struct.unpack("<II", f.read(8))
    data = json.loads(f.read(chunk_len).decode("utf-8"))

accessors = data.get("accessors", [])
lines = []
print("=== ANIMACOES NO homen.glb ===")
for i, anim in enumerate(data.get("animations", [])):
    name = anim.get("name", f"anim_{i}")
    dur = 0.0
    for s in anim.get("samplers", []):
        acc = accessors[s["input"]]
        if "max" in acc and acc["max"]:
            dur = max(dur, float(acc["max"][0]))
    if dur <= 0.01:
        dur = 1.0
    print(f"  [{i:02d}] {name} -> {dur:.3f}s")
    lines.append(f"{i},{name},{dur:.4f}")

with open(out_txt, "w", encoding="utf-8") as wf:
    wf.write("\n".join(lines) + "\n")
print(f"Mapa salvo com {len(lines)} animacoes em {out_txt}")