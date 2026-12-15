"""Gera ícones grandes estilo Duolingo/Tomô? e o som de conquista."""
from __future__ import annotations

import math
from pathlib import Path
import struct
import wave

ICONS_SVG: dict[str, str] = {
    "duo_remedio": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <ellipse cx="60" cy="108" rx="34" ry="7" fill="#121A16" opacity="0.16"/>
  <g transform="rotate(-28 60 58)">
    <rect x="34" y="16" width="52" height="84" rx="26" fill="#F4C45B" stroke="#121A16" stroke-width="6"/>
    <path d="M34 58 V42 A26 26 0 0 1 86 42 V58 Z" fill="#007A3D" stroke="#121A16" stroke-width="6"/>
    <path d="M45 34 A15 15 0 0 1 56 26" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round"/>
  </g>
  <path d="M94 20 L97 28 L105 31 L97 34 L94 42 L91 34 L83 31 L91 28 Z" fill="#F4C45B" stroke="#121A16" stroke-width="3"/>
  <circle cx="24" cy="34" r="5" fill="#2F6BFF" stroke="#121A16" stroke-width="3"/>
</svg>""",

    "duo_agua": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <ellipse cx="60" cy="109" rx="32" ry="7" fill="#121A16" opacity="0.16"/>
  <path d="M60 14 C60 14 24 54 24 76 A36 36 0 0 0 96 76 C96 54 60 14 60 14 Z"
        fill="#2F6BFF" stroke="#121A16" stroke-width="6" stroke-linejoin="round"/>
  <path d="M38 72 A22 22 0 0 1 52 46" fill="none" stroke="#BFE3FF" stroke-width="6" stroke-linecap="round"/>
  <circle cx="49" cy="76" r="4.5" fill="#121A16"/>
  <circle cx="71" cy="76" r="4.5" fill="#121A16"/>
  <path d="M53 84 Q60 91 67 84" fill="none" stroke="#121A16" stroke-width="4.5" stroke-linecap="round"/>
  <circle cx="96" cy="34" r="6" fill="#BFE3FF" stroke="#121A16" stroke-width="3.5"/>
</svg>""",

    "duo_exercicio": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <ellipse cx="60" cy="108" rx="38" ry="7" fill="#121A16" opacity="0.16"/>
  <rect x="24" y="48" width="72" height="20" rx="8" fill="#F4C45B" stroke="#121A16" stroke-width="5.5"/>
  <rect x="14" y="34" width="18" height="48" rx="9" fill="#FF8A3D" stroke="#121A16" stroke-width="5.5"/>
  <rect x="88" y="34" width="18" height="48" rx="9" fill="#FF8A3D" stroke="#121A16" stroke-width="5.5"/>
  <path d="M64 14 L48 44 H62 L55 72 L76 40 H62 Z" fill="#F4C45B" stroke="#121A16" stroke-width="4.5" stroke-linejoin="round"/>
</svg>""",

    "duo_exame": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <ellipse cx="60" cy="109" rx="34" ry="7" fill="#121A16" opacity="0.16"/>
  <path d="M60 96 C60 96 18 70 18 42 A22 22 0 0 1 60 32 A22 22 0 0 1 102 42 C102 70 60 96 60 96 Z"
        fill="#D93838" stroke="#121A16" stroke-width="6" stroke-linejoin="round"/>
  <path d="M30 38 A12 12 0 0 1 44 28" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round"/>
  <path d="M36 58 H48 L54 44 L62 72 L68 54 H84" fill="none" stroke="#FFF8EE" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",

    "duo_fogo": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <path d="M62 12 C62 12 96 42 96 74 A36 36 0 0 1 24 74 C24 54 38 38 44 34 C42 46 48 52 48 52 C46 34 62 12 62 12 Z"
        fill="#FF8A3D" stroke="#121A16" stroke-width="6" stroke-linejoin="round"/>
  <path d="M60 48 C60 48 80 64 80 82 A20 20 0 0 1 40 82 C40 68 52 58 60 48 Z"
        fill="#F4C45B" stroke="#121A16" stroke-width="4.5" stroke-linejoin="round"/>
</svg>""",

    "duo_gema": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <polygon points="36,20 84,20 104,48 60,104 16,48" fill="#2F6BFF" stroke="#121A16" stroke-width="6" stroke-linejoin="round"/>
  <polygon points="36,20 84,20 74,48 46,48" fill="#BFE3FF" stroke="#121A16" stroke-width="4" stroke-linejoin="round"/>
  <line x1="46" y1="48" x2="60" y2="104" stroke="#121A16" stroke-width="4"/>
  <line x1="74" y1="48" x2="60" y2="104" stroke="#121A16" stroke-width="4"/>
  <line x1="16" y1="48" x2="104" y2="48" stroke="#121A16" stroke-width="4"/>
</svg>""",

    "duo_bau": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <ellipse cx="60" cy="108" rx="42" ry="7" fill="#121A16" opacity="0.16"/>
  <rect x="20" y="48" width="80" height="50" rx="12" fill="#FF8A3D" stroke="#121A16" stroke-width="6"/>
  <path d="M20 52 V40 A18 18 0 0 1 38 22 H82 A18 18 0 0 1 100 40 V52 Z"
        fill="#F4C45B" stroke="#121A16" stroke-width="6"/>
  <rect x="48" y="42" width="24" height="26" rx="6" fill="#F4C45B" stroke="#121A16" stroke-width="5"/>
  <circle cx="60" cy="54" r="4" fill="#121A16"/>
  <path d="M98 14 L101 21 L108 24 L101 27 L98 34 L95 27 L88 24 L95 21 Z" fill="#F4C45B" stroke="#121A16" stroke-width="2.5"/>
</svg>""",

    "duo_coroa": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <ellipse cx="60" cy="106" rx="38" ry="7" fill="#121A16" opacity="0.16"/>
  <path d="M20 84 L14 36 L42 56 L60 24 L78 56 L106 36 L100 84 Z"
        fill="#F4C45B" stroke="#121A16" stroke-width="6" stroke-linejoin="round"/>
  <rect x="20" y="82" width="80" height="14" rx="7" fill="#FF8A3D" stroke="#121A16" stroke-width="5.5"/>
  <circle cx="60" cy="64" r="7" fill="#2F6BFF" stroke="#121A16" stroke-width="3.5"/>
  <circle cx="36" cy="68" r="5" fill="#007A3D" stroke="#121A16" stroke-width="3"/>
  <circle cx="84" cy="68" r="5" fill="#D93838" stroke="#121A16" stroke-width="3"/>
</svg>""",
}


def assets_base_dir() -> Path:
    """Resolve a pasta assets usada pelo main.py (src/tomo/assets)."""
    return Path(__file__).resolve().parent.parent / "assets"


def ensure_duo_assets() -> None:
    """Garante que os ícones grandes SVG e o som de conquista existam em assets/."""
    base = assets_base_dir()
    icons_dir = base / "icons"
    sounds_dir = base / "sounds"
    avatars_user_dir = base / "avatars_user"
    icons_dir.mkdir(parents=True, exist_ok=True)
    sounds_dir.mkdir(parents=True, exist_ok=True)
    avatars_user_dir.mkdir(parents=True, exist_ok=True)

    for name, svg in ICONS_SVG.items():
        target = icons_dir / f"{name}.svg"
        if not target.exists():
            target.write_text(svg, encoding="utf-8")

    wav_path = sounds_dir / "conquista.wav"
    if not wav_path.exists():
        _write_fanfare_wav(wav_path)


def _write_fanfare_wav(path: Path) -> None:
    taxa = 22050

    def tom(freq: float, seg: float, vol: float = 24000) -> list[int]:
        n = int(taxa * seg)
        out = []
        for i in range(n):
            if freq <= 0:
                out.append(0)
            else:
                env = min(1.0, i / 180, (n - i) / 220)
                onda = 0.78 * math.sin(2 * math.pi * freq * i / taxa) + 0.22 * math.sin(4 * math.pi * freq * i / taxa)
                out.append(int(vol * env * onda))
        return out

    fanfarra = (
        tom(523.25, 0.10, 21000)
        + tom(659.25, 0.10, 22000)
        + tom(783.99, 0.11, 23000)
        + tom(1046.50, 0.42, 26000)
    )
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(taxa)
        w.writeframes(struct.pack(f"<{len(fanfarra)}h", *fanfarra))
