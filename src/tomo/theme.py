"""Identidade visual do Tomô? — cores, fontes e utilidades de estilo."""
from __future__ import annotations

# ---- paleta brasileira: mata, sol, anil, hibisco, maracujá, açaí ----
INK = "#2B1B17"        # café (contornos e textos)
CREME = "#FFF6E5"      # fundo "areia"
BRANCO = "#FFFFFF"
VERDE = "#14B36B"
VERDE_ESC = "#0B8F55"
AMARELO = "#FFC83D"
AZUL = "#2F6BFF"
ROSA = "#FF5C8A"
LARANJA = "#FF8A3D"
ROXO = "#8B5CF6"
CEU = "#BFE3FF"
CINZA = "#8C7B75"

FONTS = {
    "Titulo": "/fonts/LilitaOne-Regular.ttf",
    "Corpo": "/fonts/Poppins-Medium.ttf",
    "CorpoLeve": "/fonts/Poppins-Regular.ttf",
    "CorpoBold": "/fonts/Poppins-Bold.ttf",
}

# cor do cabeçalho do calendário de papel, uma por mês (jan → dez)
MONTH_COLORS = [AZUL, ROSA, VERDE, LARANJA, ROXO, AMARELO,
                VERDE_ESC, AZUL, ROSA, LARANJA, ROXO, VERDE]

# escala de fonte escolhida no perfil (1.0 = normal)
_scale = {"value": 1.0}


def set_scale(v: float) -> None:
    _scale["value"] = max(0.8, min(1.4, float(v)))


def scale() -> float:
    return _scale["value"]


def alpha(hex_color: str, a: float) -> str:
    """'#RRGGBB' + opacidade → '#AARRGGBB' (formato do Flet)."""
    h = hex_color.lstrip("#")
    if len(h) == 8:
        h = h[2:]
    return f"#{int(max(0, min(1, a)) * 255):02X}{h}"
