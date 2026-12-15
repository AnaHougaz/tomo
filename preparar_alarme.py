"""Rode uma vez na raiz do projeto: cria os sons de alarme e conquista e ajusta o pyproject.toml."""
import math
import pathlib
import struct
import tomllib
import wave

TAXA = 22050


def gerar_tom(freq: float, seg: float, vol: float = 26000) -> list[int]:
    n = int(TAXA * seg)
    out = []
    for i in range(n):
        if freq <= 0:
            out.append(0)
        else:
            env = min(1.0, i / 180, (n - i) / 220)
            # fundamental + leve harmônico para timbre mais brilhante
            onda = 0.8 * math.sin(2 * math.pi * freq * i / TAXA) + 0.2 * math.sin(4 * math.pi * freq * i / TAXA)
            out.append(int(vol * env * onda))
    return out


# 1. Toque padrão do alarme Android (~6 s)
raw = pathlib.Path("android_res/raw")
raw.mkdir(parents=True, exist_ok=True)

ciclo = (
    gerar_tom(988, 0.18) + gerar_tom(0, 0.08)
    + gerar_tom(988, 0.18) + gerar_tom(0, 0.08)
    + gerar_tom(1319, 0.35) + gerar_tom(0, 0.6)
) * 4

with wave.open(str(raw / "tomo_alarme.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(TAXA)
    w.writeframes(struct.pack(f"<{len(ciclo)}h", *ciclo))

(raw / "keep.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<resources xmlns:tools="http://schemas.android.com/tools"
    tools:keep="@raw/tomo_alarme" />
''')

# 2. Som de conquista estilo Duolingo (fanfarra curta C5 -> E5 -> G5 -> C6)
sounds_dir = pathlib.Path("src/assets/sounds")
if not sounds_dir.parent.exists():
    sounds_dir = pathlib.Path("assets/sounds")
sounds_dir.mkdir(parents=True, exist_ok=True)

fanfarra = (
    gerar_tom(523.25, 0.11, 22000)   # Dó5
    + gerar_tom(659.25, 0.11, 23000) # Mi5
    + gerar_tom(783.99, 0.12, 24000) # Sol5
    + gerar_tom(1046.50, 0.42, 26000) # Dó6 brilhante
)

with wave.open(str(sounds_dir / "conquista.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(TAXA)
    w.writeframes(struct.pack(f"<{len(fanfarra)}h", *fanfarra))

# 3. Ajusta pyproject.toml
p = pathlib.Path("pyproject.toml")
t = p.read_text(encoding="utf-8")
if "res_dir" not in t:
    assert "[tool.flet.android]\n" in t
    t = t.replace("[tool.flet.android]\n", '[tool.flet.android]\nres_dir = "android_res"\n')
if "USE_FULL_SCREEN_INTENT" not in t:
    cab = "[tool.flet.android.permission]\n"
    assert cab in t
    t = t.replace(cab, cab + '"android.permission.USE_FULL_SCREEN_INTENT" = true\n')
tomllib.loads(t)
p.write_text(t, encoding="utf-8")
print("Alarme e som de conquista preparados com sucesso!")