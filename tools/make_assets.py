"""Gera toda a arte do Tomô? (mascote, avatares, ícones, padrões) em SVG.

Uso (na raiz do projeto):  python tools/make_assets.py
Escreve em src/tomo/assets/. Sem texto dentro dos SVGs (renderiza igual em qualquer lugar).
"""
from __future__ import annotations

import math
from pathlib import Path

INK = "#2B1B17"
CREME = "#FFF6E5"
VERDE, VERDE_ESC = "#14B36B", "#0B8F55"
AMARELO = "#FFC83D"
AZUL = "#2F6BFF"
ROSA = "#FF5C8A"
LARANJA = "#FF8A3D"
ROXO = "#8B5CF6"
CEU = "#BFE3FF"

ROOT = Path(__file__).resolve().parent.parent / "src" / "tomo" / "assets"


def svg(w: int, h: int, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}">{body}</svg>')


def write(rel: str, content: str) -> None:
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def star(cx, cy, r, color):
    k = r * 0.28
    return (f'<path d="M{cx} {cy-r} Q{cx+k} {cy-k} {cx+r} {cy} Q{cx+k} {cy+k} {cx} {cy+r} '
            f'Q{cx-k} {cy+k} {cx-r} {cy} Q{cx-k} {cy-k} {cx} {cy-r}Z" fill="{color}"/>')


def qmark(x, y, s, color):
    return (f'<g transform="translate({x} {y}) scale({s})" stroke="{color}" fill="none" '
            f'stroke-width="7" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M0 -14 C0 -30 26 -30 26 -12 C26 0 10 2 10 14"/>'
            f'<circle cx="10" cy="28" r="2" fill="{color}"/></g>')


# ------------------------------------------------------------------ mascote
def glove(x, y):
    return f'<circle cx="{x}" cy="{y}" r="11" fill="#fff" stroke="{INK}" stroke-width="4"/>'


def arm(d):
    return f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'


def eye(cx, px=0, py=0):
    return (f'<ellipse cx="{cx}" cy="108" rx="13" ry="15" fill="#fff" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="{cx+px}" cy="{108+py}" r="7.5" fill="{INK}"/>'
            f'<circle cx="{cx+px+2.5}" cy="{108+py-3}" r="2.5" fill="#fff"/>')


def mascot_inner(v: str) -> str:
    o: list[str] = []
    o.append(f'<ellipse cx="100" cy="291" rx="54" ry="7" fill="{INK}" opacity=".13"/>')
    tilt = {"pergunta": -6, "dorme": 7}.get(v, 0)
    o.append(f'<g transform="rotate({tilt} 100 260)">')
    # pernas + chinelos
    for x in (80, 120):
        o.append(f'<path d="M{x} 248 L{x} 274" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>')
    for x in (74, 126):
        o.append(f'<ellipse cx="{x}" cy="282" rx="23" ry="8" fill="#fff" stroke="{INK}" stroke-width="4"/>'
                 f'<path d="M{x-11} 281 L{x+1} 268 L{x+11} 281" fill="none" stroke="{AZUL}" '
                 f'stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>')
    # corpo
    o.append(f'<path d="M35 160 L35 105 A65 65 0 0 1 165 105 L165 160 Z" fill="{VERDE}"/>')
    o.append(f'<path d="M35 160 L165 160 L165 185 A65 65 0 0 1 35 185 Z" fill="{AMARELO}"/>')
    o.append(f'<path d="M35 105 A65 65 0 0 1 165 105 L165 185 A65 65 0 0 1 35 185 Z" fill="none" '
             f'stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    o.append(f'<path d="M35 160 L165 160" stroke="{INK}" stroke-width="5"/>')
    o.append(f'<path d="M52 92 Q52 70 70 56" fill="none" stroke="#fff" stroke-width="8" '
             f'stroke-linecap="round" opacity=".5"/>')
    o.append(f'<path d="M100 232 C82 218 82 198 95 198 C100 198 100 202 100 204 C100 202 100 198 105 198 '
             f'C118 198 118 218 100 232Z" fill="{ROSA}" stroke="{INK}" stroke-width="3.5" stroke-linejoin="round"/>')
    # bochechas
    o.append(f'<ellipse cx="56" cy="128" rx="10" ry="6.5" fill="{ROSA}" opacity=".75"/>'
             f'<ellipse cx="144" cy="128" rx="10" ry="6.5" fill="{ROSA}" opacity=".75"/>')
    # rosto + braços por variante
    if v == "feliz":
        o += [eye(78), eye(122)]
        o.append(f'<path d="M84 128 Q100 150 116 128Z" fill="{INK}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                 f'<ellipse cx="100" cy="138" rx="7" ry="3.5" fill="{ROSA}"/>')
        o += [arm("M36 190 Q12 200 12 224"), glove(12, 228),
              arm("M164 186 Q192 172 188 140"), glove(188, 130)]
        o += [star(24, 70, 10, AMARELO), star(176, 62, 8, ROSA), star(170, 250, 7, AZUL)]
    elif v == "pergunta":
        o += [eye(78, 3, -3), eye(122, 3, -3)]
        o.append(f'<path d="M62 86 Q76 76 92 86" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
                 f'<path d="M108 82 Q124 72 138 84" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
        o.append(f'<ellipse cx="100" cy="138" rx="6" ry="8" fill="{INK}"/>')
        o += [arm("M36 190 Q12 200 12 224"), glove(12, 228),
              arm("M164 190 Q192 176 150 156"), glove(143, 152)]
        o += [qmark(150, 34, 1.0, ROSA), qmark(14, 60, 0.7, AZUL), star(30, 24, 8, AMARELO)]
    elif v == "comemora":
        o.append(f'<path d="M64 112 Q78 92 92 112" fill="none" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>'
                 f'<path d="M108 112 Q122 92 136 112" fill="none" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>')
        o.append(f'<path d="M80 126 Q100 164 120 126Z" fill="#7A1F3D" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                 f'<ellipse cx="100" cy="144" rx="9" ry="5" fill="{ROSA}"/>')
        o += [arm("M36 186 Q6 172 10 132"), glove(10, 122),
              arm("M164 186 Q194 172 190 132"), glove(190, 122)]
        conf = [(30, 40, AMARELO), (170, 30, ROSA), (60, 14, AZUL), (140, 12, LARANJA),
                (10, 90, VERDE), (192, 86, AMARELO), (22, 250, ROSA), (180, 240, AZUL)]
        for i, (x, y, c) in enumerate(conf):
            o.append(f'<rect x="{x}" y="{y}" width="9" height="14" rx="3" fill="{c}" '
                     f'transform="rotate({i*40} {x+4} {y+7})"/>')
        o += [star(100, 18, 9, AMARELO), star(44, 66, 7, "#fff")]
    else:  # dorme
        o.append(f'<path d="M64 108 Q78 122 92 108" fill="none" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>'
                 f'<path d="M108 108 Q122 122 136 108" fill="none" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>')
        o.append(f'<path d="M91 134 Q100 141 109 134" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
        o += [arm("M36 196 Q28 226 54 234"), glove(58, 234),
              arm("M164 196 Q172 226 146 234"), glove(142, 234)]
        for (x, y, s) in [(138, 72, 1.0), (156, 44, 0.75), (170, 22, 0.55)]:
            o.append(f'<path d="M{x} {y} h{16*s} l{-16*s} {18*s} h{16*s}" fill="none" stroke="{AZUL}" '
                     f'stroke-width="{5*s+1}" stroke-linecap="round" stroke-linejoin="round"/>')
    o.append("</g>")
    return "".join(o)


# ------------------------------------------------------------------ avatares
def avatar(skin, skin_dark, bg, shirt, hair_back="", hair_front="", extra="", cheeks=True):
    face = (
        f'<rect x="87" y="120" width="26" height="34" fill="{skin_dark}"/>'
        f'<circle cx="58" cy="102" r="9" fill="{skin}"/><circle cx="142" cy="102" r="9" fill="{skin}"/>'
        f'<ellipse cx="100" cy="98" rx="42" ry="48" fill="{skin}"/>'
        f'<circle cx="84" cy="100" r="4.5" fill="{INK}"/><circle cx="116" cy="100" r="4.5" fill="{INK}"/>'
        f'<path d="M85 119 Q100 133 115 119" fill="none" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>'
        f'<path d="M98 104 Q94 112 101 113" fill="none" stroke="{skin_dark}" stroke-width="3.5" stroke-linecap="round"/>'
    )
    if cheeks:
        face += (f'<ellipse cx="72" cy="114" rx="8" ry="5" fill="{ROSA}" opacity=".45"/>'
                 f'<ellipse cx="128" cy="114" rx="8" ry="5" fill="{ROSA}" opacity=".45"/>')
    body = (f'<clipPath id="c"><circle cx="100" cy="100" r="98"/></clipPath>'
            f'<circle cx="100" cy="100" r="100" fill="{bg}"/>'
            f'<g clip-path="url(#c)">'
            f'<ellipse cx="100" cy="196" rx="72" ry="50" fill="{shirt}"/>'
            f'{hair_back}{face}{hair_front}{extra}</g>'
            f'<circle cx="100" cy="100" r="97" fill="none" stroke="{INK}" stroke-width="5"/>')
    return svg(200, 200, body)


def make_avatars():
    curls = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#2B1B17"/>' for x, y, r in
                    [(56, 100, 22), (60, 70, 24), (82, 48, 26), (112, 46, 26), (140, 68, 24),
                     (146, 100, 22), (100, 40, 22), (70, 120, 14), (130, 120, 14)])
    fringe = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#2B1B17"/>' for x, y, r in
                     [(74, 62, 15), (96, 56, 16), (120, 60, 15)])
    yield "avatar_1", avatar("#C98B5E", "#A96F46", AMARELO, ROSA, curls, fringe)

    cap = (f'<path d="M56 82 Q100 24 144 82 Z" fill="{VERDE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
           f'<path d="M104 80 L162 84 Q168 94 152 94 L104 88Z" fill="{VERDE_ESC}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    mustache = f'<path d="M80 114 Q100 106 120 114 Q100 124 80 114Z" fill="#E8E8EE" stroke="{INK}" stroke-width="2"/>'
    yield "avatar_2", avatar("#7A4A32", "#5E3622", CEU, AZUL, "", cap, mustache)

    hairb = (f'<circle cx="100" cy="42" r="19" fill="#E9E9F0" stroke="#C9C9D6" stroke-width="2"/>'
             f'<ellipse cx="100" cy="82" rx="50" ry="44" fill="#E9E9F0"/>')
    glasses = (f'<circle cx="84" cy="100" r="13" fill="none" stroke="{INK}" stroke-width="3.5"/>'
               f'<circle cx="116" cy="100" r="13" fill="none" stroke="{INK}" stroke-width="3.5"/>'
               f'<path d="M97 100 H103" stroke="{INK}" stroke-width="3.5"/>')
    fringe = f'<path d="M58 88 Q70 52 100 56 Q130 52 142 88 Q120 66 100 70 Q80 66 58 88Z" fill="#E9E9F0"/>'
    yield "avatar_3", avatar("#F2C6A0", "#D9A87E", "#FFD3E0", LARANJA, hairb, fringe, glasses)

    turb = (f'<path d="M54 90 Q52 36 100 34 Q148 36 146 90 Q122 62 100 64 Q78 62 54 90Z" fill="{ROSA}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M64 72 Q100 46 138 72" fill="none" stroke="{AMARELO}" stroke-width="6" stroke-linecap="round"/>'
            f'<path d="M58 84 Q100 54 142 84" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".8"/>'
            f'<circle cx="138" cy="48" r="14" fill="{ROSA}" stroke="{INK}" stroke-width="4"/>')
    earrings = (f'<circle cx="56" cy="122" r="6" fill="{AMARELO}" stroke="{INK}" stroke-width="2.5"/>'
                f'<circle cx="144" cy="122" r="6" fill="{AMARELO}" stroke="{INK}" stroke-width="2.5"/>')
    yield "avatar_4", avatar("#5B3524", "#432514", "#D9C7FF", VERDE, "", turb, earrings)

    hair = f'<path d="M56 92 Q52 40 100 40 Q148 40 144 92 Q132 64 100 66 Q68 64 56 92Z" fill="#6B3F22"/>'
    beard = (f'<path d="M60 104 Q60 152 100 152 Q140 152 140 104 Q130 132 100 132 Q70 132 60 104Z" fill="#6B3F22"/>')
    yield "avatar_5", avatar("#F0B98D", "#D79C70", "#FFD2A8", VERDE_ESC, "", hair + beard)

    hairb = f'<path d="M50 96 Q48 34 100 34 Q152 34 150 96 L160 175 L40 175Z" fill="#1E1412"/>'
    fringe = f'<path d="M58 90 Q62 54 100 54 Q138 54 142 90 Q120 66 100 70 Q80 66 58 90Z" fill="#1E1412"/>'
    pet = [(72, 36, 0), (108, 36, 72), (118, 66, 144), (90, 66, 216), (80, 46, 288)]
    flor = "".join(f'<ellipse cx="0" cy="-10" rx="7" ry="11" fill="{ROSA}" stroke="{INK}" stroke-width="2.5" transform="rotate({a})"/>'
                   for a in (0, 72, 144, 216, 288))
    flor = f'<g transform="translate(142 62)">{flor}<circle r="4" fill="{AMARELO}"/></g>'
    yield "avatar_6", avatar("#A8693F", "#8A5230", "#C8F2DA", ROXO, hairb, fringe, flor)


# ------------------------------------------------------------------ ícones de remédio
def make_icons():
    def sw(extra=""):
        return f'stroke="{INK}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round" {extra}'

    yield "redondo", svg(64, 64,
        f'<circle cx="32" cy="32" r="22" fill="#fff" {sw()}/>'
        f'<path d="M14 44 A22 22 0 0 0 50 48 A22 22 0 0 1 14 44Z" fill="{ROSA}" opacity=".0"/>'
        f'<path d="M18 38 L46 26" {sw()} fill="none"/>'
        f'<path d="M20 22 Q26 14 36 13" fill="none" stroke="{AMARELO}" stroke-width="5" stroke-linecap="round"/>')
    yield "capsula", svg(64, 64,
        f'<g transform="rotate(-38 32 32)">'
        f'<path d="M32 20 H20 A12 12 0 0 0 20 44 H32Z" fill="{ROSA}" {sw()}/>'
        f'<path d="M32 20 H44 A12 12 0 0 1 44 44 H32Z" fill="#fff" {sw()}/>'
        f'<path d="M14 28 Q15 24 20 24" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".8"/></g>')
    yield "gotas", svg(64, 64,
        f'<path d="M32 7 C32 7 13 30 13 42 A19 19 0 0 0 51 42 C51 30 32 7 32 7Z" fill="{AZUL}" {sw()}/>'
        f'<path d="M22 42 Q22 50 29 53" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".8"/>')
    rays = "".join(
        f'<path d="M{32+19*math.cos(a):.1f} {32+19*math.sin(a):.1f} L{32+26*math.cos(a):.1f} {32+26*math.sin(a):.1f}" {sw()} fill="none"/>'
        for a in [i * math.pi / 4 for i in range(8)])
    yield "sol", svg(64, 64, f'{rays}<circle cx="32" cy="32" r="13" fill="{AMARELO}" {sw()}/>')
    yield "lua", svg(64, 64,
        f'<path d="M40 8 A25 25 0 1 0 56 40 A20 20 0 0 1 40 8Z" fill="{ROXO}" {sw()}/>'
        f'<circle cx="46" cy="14" r="2.5" fill="{AMARELO}"/><circle cx="54" cy="24" r="2" fill="{AMARELO}"/>')
    yield "xarope", svg(64, 64,
        f'<rect x="17" y="24" width="30" height="34" rx="7" fill="{ROSA}" {sw()}/>'
        f'<rect x="24" y="10" width="16" height="16" fill="#fff" {sw()}/>'
        f'<rect x="22" y="5" width="20" height="8" rx="3" fill="{AZUL}" {sw()}/>'
        f'<rect x="22" y="33" width="20" height="14" rx="3" fill="#fff" stroke="{INK}" stroke-width="2.5"/>')
    yield "coracao", svg(64, 64,
        f'<path d="M32 56 C8 40 8 18 22 16 C28 15 31 19 32 22 C33 19 36 15 42 16 C56 18 56 40 32 56Z" '
        f'fill="{ROSA}" {sw()}/><path d="M17 26 Q18 21 23 21" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".8"/>')
    yield "folha", svg(64, 64,
        f'<path d="M10 54 C8 24 28 8 56 8 C58 36 40 56 10 54Z" fill="{VERDE}" {sw()}/>'
        f'<path d="M10 54 C22 40 34 28 46 18" fill="none" {sw()}/>')


# ------------------------------------------------------------------ padrões
def make_patterns():
    waves = []
    for i, c in enumerate([VERDE, AMARELO, AZUL, ROSA]):
        y = 12 + i * 11
        d = f"M0 {y} " + " ".join(f"Q{x+15} {y-9} {x+30} {y} T{x+60} {y}" for x in range(0, 480, 60))
        waves.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round"/>')
    yield "onda", svg(480, 60, "".join(waves))

    def leaf(rot, color, s=1.0):
        return (f'<g transform="translate(40 190) rotate({rot}) scale({s})">'
                f'<path d="M0 0 C10 -50 60 -80 120 -70 C110 -20 60 10 0 0Z" fill="{color}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                f'<path d="M0 0 C40 -20 80 -40 112 -66" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/></g>')
    yield "folhas", svg(200, 200,
        leaf(-70, VERDE_ESC, 0.9) + leaf(-35, VERDE, 1.1) + leaf(0, "#5FD08F", 1.0) + leaf(-100, VERDE, 0.7)
        + star(160, 40, 10, AMARELO) + star(176, 90, 6, ROSA))


def make_app_icon():
    inner = mascot_inner("feliz")
    yield "icon", svg(512, 512,
        f'<rect width="512" height="512" rx="120" fill="{AMARELO}"/>'
        f'<circle cx="256" cy="256" r="190" fill="{CREME}"/>'
        f'<g transform="translate(96 40) scale(1.6)">{inner}</g>')


# ------------------------------------------------------------------ avatares extras (7–31)
SKINS = {  # (pele, sombra)
    "clara": ("#F6D2B0", "#DDAF86"), "bege": ("#E8B48A", "#CC9468"), "parda": ("#C98B5E", "#A96F46"),
    "morena": ("#A8693F", "#8A5230"), "negra": ("#7A4A32", "#5E3622"), "retinta": ("#5B3524", "#432514"),
}
HAIR = {"preto": "#1E1412", "castanho": "#6B3F22", "ruivo": "#C2562B", "loiro": "#E8C25A",
        "grisalho": "#D5D5E0", "azul": "#3B6BFF", "rosa": "#FF6FA3"}


def _hair(style, c):
    """(atrás do rosto, na frente do rosto)"""
    f = lambda d: f'<path d="{d}" fill="{c}"/>'
    if style == "curto":
        return "", f("M56 92 Q52 42 100 40 Q148 42 144 92 Q132 66 100 68 Q68 66 56 92Z")
    if style == "topete":
        return "", f("M54 94 Q44 44 96 38 Q148 34 146 94 Q134 62 100 62 Q70 62 54 94Z") + \
            f'<circle cx="112" cy="46" r="17" fill="{c}"/>'
    if style == "crespo":
        back = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r in
                       [(50, 98, 22), (50, 66, 28), (74, 40, 30), (104, 30, 32), (132, 40, 30),
                        (152, 66, 28), (152, 98, 22), (100, 52, 34)])
        return back, "".join(f'<circle cx="{x}" cy="{y}" r="13" fill="{c}"/>' for x in (76, 100, 124) for y in (60,))
    if style == "liso_longo":
        return f(f"M50 96 Q48 34 100 34 Q152 34 150 96 L160 182 L40 182Z"), \
            f("M56 92 Q60 52 100 52 Q140 52 144 92 Q124 64 100 70 Q76 62 56 92Z")
    if style == "ondulado":
        return f("M48 96 Q44 34 100 34 Q156 34 152 96 Q166 130 150 162 Q136 152 132 126 L68 126 Q64 152 50 162 Q34 130 48 96Z"), \
            f("M56 94 Q60 52 100 50 Q140 52 144 94 Q126 70 100 74 Q74 70 56 94Z")
    if style == "coque":
        return f'<circle cx="100" cy="34" r="17" fill="{c}"/>', f("M54 94 Q50 44 100 42 Q150 44 146 94 Q130 64 100 66 Q70 64 54 94Z")
    if style == "trancas":
        b = ""
        for sd in (-1, 1):
            x = 100 + sd * 50
            b += "".join(f'<ellipse cx="{x}" cy="{116 + i * 17}" rx="9" ry="11" fill="{c}"/>' for i in range(4))
            b += f'<circle cx="{x}" cy="{186 - 4}" r="5" fill="{AMARELO}"/>'
        return b, f("M54 94 Q50 42 100 40 Q150 42 146 94 Q130 66 100 68 Q70 66 54 94Z") + \
            f'<path d="M100 42 L100 68" stroke="{INK}" stroke-width="2" opacity=".4"/>'
    if style == "dread":
        b = "".join(f'<rect x="{x}" y="{y}" width="11" height="{h}" rx="5.5" fill="{c}"/>'
                    for x, y, h in [(42, 82, 66), (56, 70, 82), (134, 70, 82), (148, 82, 66), (70, 56, 40), (120, 56, 40)])
        return b, f("M54 94 Q50 40 100 38 Q150 40 146 94 Q130 62 100 64 Q70 62 54 94Z")
    if style == "careca":
        return "", f'<path d="M78 62 Q92 52 108 54" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".45"/>'
    if style == "cacheado":
        back = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r in
                       [(56, 100, 22), (60, 70, 24), (82, 48, 26), (112, 46, 26), (140, 68, 24),
                        (146, 100, 22), (100, 40, 22), (70, 120, 14), (130, 120, 14)])
        return back, "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r in [(74, 62, 15), (96, 56, 16), (120, 60, 15)])
    return "", ""


def _acc(name, skin_dark, hair_c):
    if name == "oculos":
        return (f'<circle cx="84" cy="100" r="13" fill="none" stroke="{INK}" stroke-width="3.5"/>'
                f'<circle cx="116" cy="100" r="13" fill="none" stroke="{INK}" stroke-width="3.5"/>'
                f'<path d="M97 100 H103" stroke="{INK}" stroke-width="3.5"/>')
    if name == "oculos_q":
        return (f'<rect x="69" y="89" width="28" height="22" rx="6" fill="none" stroke="{ROSA}" stroke-width="4"/>'
                f'<rect x="103" y="89" width="28" height="22" rx="6" fill="none" stroke="{ROSA}" stroke-width="4"/>'
                f'<path d="M97 98 H103" stroke="{ROSA}" stroke-width="4"/>')
    if name == "barba":
        return (f'<path d="M60 104 Q60 152 100 152 Q140 152 140 104 Q130 132 100 132 Q70 132 60 104Z" fill="{hair_c}"/>')
    if name == "bigode":
        return f'<path d="M80 114 Q100 106 120 114 Q100 124 80 114Z" fill="{hair_c}" stroke="{INK}" stroke-width="1.5"/>'
    if name == "brincos":
        return (f'<circle cx="56" cy="122" r="6" fill="{AMARELO}" stroke="{INK}" stroke-width="2.5"/>'
                f'<circle cx="144" cy="122" r="6" fill="{AMARELO}" stroke="{INK}" stroke-width="2.5"/>')
    if name == "sardas":
        return "".join(f'<circle cx="{x}" cy="{y}" r="2" fill="{skin_dark}"/>' for x, y in
                       [(72, 108), (80, 112), (68, 114), (128, 108), (120, 112), (132, 114)])
    if name == "flor":
        pet = "".join(f'<ellipse cx="0" cy="-10" rx="7" ry="11" fill="{ROSA}" stroke="{INK}" stroke-width="2.5" transform="rotate({a})"/>'
                      for a in (0, 72, 144, 216, 288))
        return f'<g transform="translate(142 62)">{pet}<circle r="4" fill="{AMARELO}"/></g>'
    return ""


def avatar2(skin, hair_style, hair_color, bg, shirt, acc=(), wrap=None):
    sk, sd = SKINS[skin]
    hc = HAIR.get(hair_color, hair_color)
    back, front = _hair(hair_style, hc)
    extra = "".join(_acc(a, sd, hc) for a in acc)
    if wrap:  # hijab: lenço envolvendo o rosto
        back = f'<path d="M42 102 Q38 28 100 26 Q162 28 158 102 L164 184 L36 184Z" fill="{wrap}" stroke="{INK}" stroke-width="3"/>'
        front = (f'<path d="M58 98 Q54 50 100 48 Q146 50 142 98 Q140 64 100 66 Q60 64 58 98Z" fill="{wrap}"/>'
                 f'<path d="M64 78 Q100 56 136 78" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".7"/>')
    return avatar(sk, sd, bg, shirt, back, front, extra)


ROSA_CL, VERDE_CL, ROXO_CL, LAR_CL = "#FFD3E0", "#C8F2DA", "#D9C7FF", "#FFD2A8"
EXTRA_AVATARS = [  # (pele, cabelo, cor, fundo, camisa, acessórios, lenço)
    ("retinta", "crespo", "preto", AMARELO, ROSA, ("brincos",), None),
    ("parda", "liso_longo", "castanho", CEU, AZUL, ("oculos",), None),
    ("clara", "ondulado", "ruivo", ROSA_CL, VERDE, ("sardas",), None),
    ("negra", "careca", "preto", LAR_CL, ROXO, ("barba",), None),
    ("morena", "coque", "preto", VERDE_CL, AMARELO, ("flor",), None),
    ("clara", "curto", "loiro", ROXO_CL, AZUL, ("oculos_q",), None),
    ("parda", "topete", "preto", CEU, LARANJA, ("bigode",), None),
    ("retinta", "trancas", "preto", AMARELO, VERDE, (), None),
    ("clara", "cacheado", "grisalho", ROSA_CL, ROXO, ("oculos",), None),
    ("morena", "curto", "preto", VERDE_CL, "#FFFFFF", (), ROXO),
    ("negra", "dread", "preto", LARANJA, AZUL, (), None),
    ("clara", "careca", "grisalho", CEU, VERDE_ESC, ("bigode", "oculos"), None),
    ("parda", "liso_longo", "azul", ROXO_CL, ROSA, ("brincos",), None),
    ("morena", "crespo", "castanho", AMARELO, AZUL, ("barba",), None),
    ("clara", "liso_longo", "loiro", CEU, ROSA, ("flor",), None),
    ("negra", "curto", "grisalho", ROSA_CL, LARANJA, ("barba", "oculos"), None),
    ("parda", "ondulado", "preto", VERDE_CL, ROXO, ("sardas",), None),
    ("retinta", "coque", "preto", AMARELO, VERDE, ("oculos_q", "brincos"), None),
    ("clara", "cacheado", "ruivo", LAR_CL, AZUL, (), None),
    ("morena", "topete", "castanho", CEU, ROSA, ("barba",), None),
    ("parda", "curto", "rosa", ROXO_CL, AMARELO, ("brincos",), None),
    ("negra", "careca", "preto", ROSA_CL, VERDE, ("oculos",), None),
    ("clara", "careca", "ruivo", VERDE_CL, LARANJA, ("barba",), None),
]


def make_extra_avatars():
    for i, (sk, st, hc, bg, sh, acc, wrap) in enumerate(EXTRA_AVATARS, start=7):
        yield f"avatar_{i}", avatar2(sk, st, hc, bg, sh, acc, wrap)
    # o próprio Tomô como avatar
    n = 7 + len(EXTRA_AVATARS)
    yield f"avatar_{n}", svg(200, 200,
        f'<clipPath id="c"><circle cx="100" cy="100" r="98"/></clipPath><circle cx="100" cy="100" r="100" fill="{AMARELO}"/>'
        f'<g clip-path="url(#c)"><g transform="translate(34 14) scale(.66)">{mascot_inner("feliz")}</g></g>'
        f'<circle cx="100" cy="100" r="97" fill="none" stroke="{INK}" stroke-width="5"/>')


def make_icons_app():
    """Ícones do app (iOS exige PNG quadrado, opaco, 1024x1024). Salva SVG; o PNG sai do export."""
    inner = mascot_inner("feliz")

    def build(scale, cy):
        s = scale
        return svg(1024, 1024,
            f'<rect width="1024" height="1024" fill="{AMARELO}"/>'
            f'<circle cx="512" cy="512" r="400" fill="{CREME}"/>'
            f'<g transform="translate({512 - 100 * s:.1f} {cy - 150 * s:.1f}) scale({s})">{inner}</g>')
    yield "icon_ios", build(1.95, 520)
    yield "icon_android", build(1.55, 520)      # mais folga: o Android recorta as bordas


def main() -> None:
    for name in ("feliz", "pergunta", "comemora", "dorme"):
        write(f"images/mascote/{name}.svg", svg(200, 300, mascot_inner(name)))
    for name, s in make_avatars():
        write(f"images/avatars/{name}.svg", s)
    for name, s in make_extra_avatars():
        write(f"images/avatars/{name}.svg", s)
    for name, s in make_icons_app():
        write(f"images/{name}.svg", s)
    for name, s in make_icons():
        write(f"icons/{name}.svg", s)
    for name, s in list(make_patterns()) + list(make_app_icon()):
        write(f"images/{name}.svg", s)
    print("ok →", ROOT)


if __name__ == "__main__":
    main()