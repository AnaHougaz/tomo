"""Identidade visual do Tomô?."""
from __future__ import annotations

INK = "#121A16"        # Quase preto (mais escuro para leitura)
CREME = "#FFF8EE"      # Fundo base
BRANCO = "#FFFFFF"
VERDE = "#007A3D"      # Verde principal
VERDE_ESC = "#00552A"  # Verde escuro
VERDE_CLARO = "#D6EADF" # Verde pastel
VERMELHO = "#D93838"   # Vermelho vibrante
ROSA = "#D93838"       # Mantido para compatibilidade
AMARELO = "#F4C45B"    # Amarelo
CINZA = "#5C6660"      # Cinza escuro (legível)
AZUL = "#2F6BFF"
ROXO = "#8E6CC8"  # ajuste o tom para combinar com a sua paleta

# --- Cores restauradas (exigidas pelo calendário) ---
ROXO = "#8B5CF6"
LARANJA = "#FF8A3D"
CEU = "#BFE3FF"

FONTS = {
    "Titulo": "/fonts/LilitaOne-Regular.ttf",
    "Corpo": "/fonts/Poppins-Medium.ttf",
    "CorpoLeve": "/fonts/Poppins-Medium.ttf",
    "CorpoBold": "/fonts/Poppins-Bold.ttf",
}

MONTH_COLORS = [VERDE, VERDE_CLARO, AMARELO, VERDE, VERMELHO, AMARELO,
                VERDE, VERDE_CLARO, AMARELO, VERDE, VERMELHO, AMARELO]

_scale = {"value": 1.05}

def set_scale(v: float) -> None:
    _scale["value"] = max(0.85, min(1.4, float(v)))

def scale() -> float:
    return _scale["value"]

def alpha(hex_color: str, a: float) -> str:
    h = hex_color.lstrip("#")
    if len(h) == 8: h = h[2:]
    return f"#{int(max(0, min(1, a)) * 255):02X}{h}"
