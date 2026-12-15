"""Rode uma vez na raiz do projeto: gera o som de conquista estilo Duolingo."""
import math
import pathlib
import struct
import wave

out = pathlib.Path("src/assets/sounds")
out.mkdir(parents=True, exist_ok=True)

TAXA = 22050


def nota(freq: float, seg: float) -> list[int]:
    n = int(TAXA * seg)
    return [
        int(24000 * min(1, i / 140, (n - i) / 280) * math.sin(2 * math.pi * freq * i / TAXA))
        for i in range(n)
    ]


# Fanfarra curta e alegre (Dó5 -> Mi5 -> Sol5 -> Dó6)
som = nota(523.25, 0.08) + nota(659.25, 0.08) + nota(783.99, 0.08) + nota(1046.50, 0.34)

with wave.open(str(out / "conquista.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(TAXA)
    w.writeframes(struct.pack(f"<{len(som)}h", *som))

print("Som de conquista criado em src/assets/sounds/conquista.wav")