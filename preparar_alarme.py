"""Rode uma vez na raiz do projeto: cria o som do alarme e ajusta o pyproject.toml."""
import math, pathlib, struct, tomllib, wave

raw = pathlib.Path("android_res/raw")
raw.mkdir(parents=True, exist_ok=True)

# toque padrão: três bipes e uma pausa, repetidos (~6 s)
TAXA = 22050
def tom(freq, seg):
    n = int(TAXA * seg)
    return [int(26000 * min(1, i / 200, (n - i) / 200) * math.sin(2 * math.pi * freq * i / TAXA))
            if freq else 0 for i in range(n)]

ciclo = (tom(988, .18) + tom(0, .08) + tom(988, .18) + tom(0, .08) + tom(1319, .35) + tom(0, .6)) * 4
with wave.open(str(raw / "tomo_alarme.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(TAXA)
    w.writeframes(struct.pack(f"<{len(ciclo)}h", *ciclo))

# impede o build de descartar o som
(raw / "keep.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<resources xmlns:tools="http://schemas.android.com/tools"
    tools:keep="@raw/tomo_alarme" />
''')

p = pathlib.Path("pyproject.toml")
t = p.read_text()
if "res_dir" not in t:
    assert "[tool.flet.android]\n" in t
    t = t.replace("[tool.flet.android]\n", '[tool.flet.android]\nres_dir = "android_res"\n')
if "USE_FULL_SCREEN_INTENT" not in t:
    cab = "[tool.flet.android.permission]\n"
    assert cab in t
    t = t.replace(cab, cab + '"android.permission.USE_FULL_SCREEN_INTENT" = true\n')
tomllib.loads(t)
p.write_text(t)
print("alarme preparado")