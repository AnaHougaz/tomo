"""Peças reutilizáveis de interface do Tomô? (compatível com Flet 0.28 e 1.x)."""
from __future__ import annotations

import base64
import os
import re
from pathlib import Path
from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.models.medication import Medication
from tomo.models.routine import RoutineExam

_FIT = getattr(ft, "BoxFit", None) or getattr(ft, "ImageFit")

ICON_KEYS = {"redondo", "capsula", "gotas", "sol", "lua", "xarope", "coracao", "folha"}
LEGACY_ICONS = {"💊": "capsula", "🌞": "sol", "🌙": "lua", "💧": "gotas", "❤️": "coracao"}


def _svg_data_uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


HERO_EXAME_SVG = _svg_data_uri("""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 150 120">
  <path d="M36 94 C16 90 12 72 26 62 C36 68 40 80 36 94 Z" fill="#43A047" stroke="#1E241E" stroke-width="3.5" stroke-linejoin="round"/>
  <path d="M40 96 C26 98 18 88 22 78 C32 80 38 88 40 96 Z" fill="#66BB6A" stroke="#1E241E" stroke-width="3.5" stroke-linejoin="round"/>
  <rect x="40" y="22" width="56" height="74" rx="12" fill="#FFFFFF" stroke="#1E241E" stroke-width="3.8"/>
  <rect x="55" y="14" width="26" height="14" rx="6" fill="#FFCA28" stroke="#1E241E" stroke-width="3.5"/>
  <line x1="52" y1="44" x2="84" y2="44" stroke="#1E241E" stroke-width="3.5" stroke-linecap="round"/>
  <line x1="52" y1="58" x2="78" y2="58" stroke="#43A047" stroke-width="3.5" stroke-linecap="round"/>
  <line x1="52" y1="72" x2="72" y2="72" stroke="#1E241E" stroke-width="3.5" stroke-linecap="round"/>
  <g transform="rotate(18 104 64)">
    <rect x="94" y="28" width="20" height="66" rx="10" fill="#E1F5FE" stroke="#1E241E" stroke-width="3.8"/>
    <path d="M96 58 L112 58 L112 83 A8 8 0 0 1 96 83 Z" fill="#4FC3F7"/>
    <rect x="90" y="22" width="28" height="9" rx="4.5" fill="#F06292" stroke="#1E241E" stroke-width="3.5"/>
    <circle cx="102" cy="68" r="2.5" fill="#FFFFFF"/>
    <circle cx="107" cy="76" r="2" fill="#FFFFFF"/>
  </g>
  <path d="M24 28 L27 35 L34 38 L27 41 L24 48 L21 41 L14 38 L21 35 Z" fill="#F48FB1"/>
  <path d="M128 18 L130 23 L135 25 L130 27 L128 32 L126 27 L121 25 L126 23 Z" fill="#FFCA28"/>
</svg>
""")

HERO_CONSULTA_SVG = _svg_data_uri("""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 150 120">
  <path d="M36 94 C16 90 12 72 26 62 C36 68 40 80 36 94 Z" fill="#43A047" stroke="#1E241E" stroke-width="3.5" stroke-linejoin="round"/>
  <path d="M40 96 C26 98 18 88 22 78 C32 80 38 88 40 96 Z" fill="#66BB6A" stroke="#1E241E" stroke-width="3.5" stroke-linejoin="round"/>
  <rect x="42" y="22" width="66" height="72" rx="20" fill="#A5D6A7" stroke="#1E241E" stroke-width="3.8"/>
  <path d="M75 74 C75 74 53 60 53 45 C53 37 60 32 67 32 C71 32 74 34 75 37 C76 34 79 32 83 32 C90 32 97 37 97 45 C97 60 75 74 75 74 Z" fill="#F06292" stroke="#1E241E" stroke-width="3.5" stroke-linejoin="round"/>
  <path d="M75 43 V57 M68 50 H82" stroke="#FFFFFF" stroke-width="3.8" stroke-linecap="round"/>
  <path d="M98 70 C114 70 118 86 106 94 C94 102 74 96 74 84" fill="none" stroke="#1E241E" stroke-width="4" stroke-linecap="round"/>
  <circle cx="114" cy="64" r="9" fill="#4FC3F7" stroke="#1E241E" stroke-width="3.5"/>
  <circle cx="114" cy="64" r="3.5" fill="#FFFFFF"/>
  <path d="M24 26 L27 33 L34 36 L27 39 L24 46 L21 39 L14 36 L21 33 Z" fill="#F48FB1"/>
  <path d="M126 20 L128 25 L133 27 L128 29 L126 34 L124 29 L119 27 L124 25 Z" fill="#FFCA28"/>
</svg>
""")


def hero_illustration(kind: str, height: float = 110) -> ft.Image:
    if kind == "exame":
        return ft.Image(src=HERO_EXAME_SVG, height=height, width=height * 1.25, fit=_FIT.CONTAIN)
    if kind == "consulta":
        return ft.Image(src=HERO_CONSULTA_SVG, height=height, width=height * 1.25, fit=_FIT.CONTAIN)
    return image("/images/frasco.svg", height=height)


def _build_extra_avatars() -> list[str]:
    presets = [
        ("#A5D6A7", "#F7C8A6", "#3B2820", "short", None),
        ("#90CAF9", "#E0A982", "#1E241E", "curly", "glasses"),
        ("#FFE082", "#F5CBA7", "#8D4925", "bun", None),
        ("#F48FB1", "#C68642", "#1E241E", "afro", None),
        ("#CE93D8", "#F9D5B8", "#5D4037", "long", "glasses"),
        ("#80DEEA", "#8D5524", "#1E241E", "short", "beard"),
        ("#FFCC80", "#F3C19D", "#D84315", "bob", None),
        ("#C5E1A5", "#D79E73", "#ECEFF1", "short", "glasses"),
        ("#B39DDB", "#F7C8A6", "#263238", "ponytail", None),
        ("#EF9A9A", "#A66A3F", "#1E241E", "curly", None),
        ("#81D4FA", "#F5CBA7", "#B0BEC5", "bun", "glasses"),
        ("#FFF59D", "#E0A982", "#4E342E", "short", "hat"),
        ("#A5D6A7", "#6F4E37", "#1E241E", "afro", "glasses"),
        ("#F8BBD0", "#F9D5B8", "#6D4C41", "long", None),
        ("#B2DFDB", "#C68642", "#1E241E", "short", "beard"),
        ("#FFE082", "#F7C8A6", "#3E2723", "bob", "glasses"),
        ("#9FA8DA", "#8D5524", "#1E241E", "curly", "hat"),
        ("#FFAB91", "#F5CBA7", "#795548", "ponytail", None),
        ("#80CBC4", "#D79E73", "#CFD8DC", "short", "beard"),
        ("#E6EE9C", "#F9D5B8", "#5D4037", "bun", None),
        ("#90CAF9", "#A66A3F", "#1E241E", "long", "glasses"),
        ("#F48FB1", "#F7C8A6", "#4A148C", "bob", None),
        ("#CE93D8", "#E0A982", "#263238", "curly", None),
        ("#A5D6A7", "#F5CBA7", "#ECEFF1", "bun", "glasses"),
    ]
    out: list[str] = []
    for bg, skin, hair, style, acc in presets:
        back_hair = ""
        front_hair = ""
        if style == "long":
            back_hair = f'<rect x="26" y="34" width="48" height="46" rx="22" fill="{hair}" stroke="#1E241E" stroke-width="3.5"/>'
            front_hair = f'<path d="M28 44 Q50 24 72 44 Q66 32 50 32 Q34 32 28 44 Z" fill="{hair}" stroke="#1E241E" stroke-width="3"/>'
        elif style == "bob":
            back_hair = f'<rect x="25" y="32" width="50" height="38" rx="20" fill="{hair}" stroke="#1E241E" stroke-width="3.5"/>'
            front_hair = f'<path d="M27 44 Q50 26 73 44 L70 36 Q50 22 30 36 Z" fill="{hair}" stroke="#1E241E" stroke-width="3"/>'
        elif style == "bun":
            back_hair = f'<circle cx="50" cy="21" r="12" fill="{hair}" stroke="#1E241E" stroke-width="3.5"/>'
            front_hair = f'<path d="M29 44 Q50 24 71 44 Q64 31 50 31 Q36 31 29 44 Z" fill="{hair}" stroke="#1E241E" stroke-width="3"/>'
        elif style == "ponytail":
            back_hair = f'<ellipse cx="74" cy="40" rx="10" ry="18" transform="rotate(20 74 40)" fill="{hair}" stroke="#1E241E" stroke-width="3.5"/>'
            front_hair = f'<path d="M29 44 Q50 24 71 44 Q64 31 50 31 Q36 31 29 44 Z" fill="{hair}" stroke="#1E241E" stroke-width="3"/>'
        elif style == "curly":
            front_hair = (
                f'<g fill="{hair}" stroke="#1E241E" stroke-width="3">'
                '<circle cx="32" cy="34" r="9"/><circle cx="44" cy="27" r="10"/>'
                '<circle cx="57" cy="27" r="10"/><circle cx="68" cy="34" r="9"/>'
                '</g>'
            )
        elif style == "afro":
            back_hair = f'<circle cx="50" cy="42" r="29" fill="{hair}" stroke="#1E241E" stroke-width="3.5"/>'
            front_hair = f'<path d="M30 40 Q50 26 70 40" fill="none" stroke="#1E241E" stroke-width="3"/>'
        else:
            front_hair = f'<path d="M29 44 Q32 25 50 25 Q68 25 71 44 Q62 33 50 33 Q38 33 29 44 Z" fill="{hair}" stroke="#1E241E" stroke-width="3"/>'

        extra = ""
        if acc == "glasses":
            extra = (
                '<g fill="none" stroke="#1E241E" stroke-width="2.8">'
                '<circle cx="41" cy="51" r="7" fill="#FFFFFF" fill-opacity="0.35"/>'
                '<circle cx="59" cy="51" r="7" fill="#FFFFFF" fill-opacity="0.35"/>'
                '<line x1="48" y1="51" x2="52" y2="51"/>'
                '</g>'
            )
        elif acc == "beard":
            extra = f'<path d="M33 55 Q34 73 50 74 Q66 73 67 55 Q60 63 50 63 Q40 63 33 55 Z" fill="{hair}" stroke="#1E241E" stroke-width="2.5"/>'
        elif acc == "hat":
            extra = (
                '<path d="M28 35 Q50 16 72 35 Z" fill="#43A047" stroke="#1E241E" stroke-width="3"/>'
                '<rect x="22" y="33" width="56" height="6" rx="3" fill="#FDD835" stroke="#1E241E" stroke-width="2.5"/>'
            )

        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            f'<circle cx="50" cy="50" r="48" fill="{bg}"/>'
            f'{back_hair}'
            f'<path d="M26 95 C26 76 74 76 74 95 Z" fill="#FFFFFF" stroke="#1E241E" stroke-width="3.5"/>'
            f'<rect x="44" y="65" width="12" height="14" rx="5" fill="{skin}" stroke="#1E241E" stroke-width="3"/>'
            f'<ellipse cx="50" cy="50" rx="20" ry="22" fill="{skin}" stroke="#1E241E" stroke-width="3.5"/>'
            f'{front_hair}'
            f'<circle cx="41" cy="51" r="2.6" fill="#1E241E"/>'
            f'<circle cx="59" cy="51" r="2.6" fill="#1E241E"/>'
            f'<circle cx="35" cy="57" r="3" fill="#FF8A80" opacity="0.6"/>'
            f'<circle cx="65" cy="57" r="3" fill="#FF8A80" opacity="0.6"/>'
            f'<path d="M43 60 Q50 66 57 60" fill="none" stroke="#1E241E" stroke-width="3" stroke-linecap="round"/>'
            f'{extra}'
            f'</svg>'
        )
        out.append(_svg_data_uri(svg))
    return out


def _discover_avatars() -> list[str]:
    assets_dir = Path(__file__).resolve().parent.parent / "assets" / "images" / "avatars"
    found: list[str] = []
    if assets_dir.is_dir():
        files = sorted(
            [p for p in assets_dir.iterdir() if p.suffix.lower() in (".svg", ".png", ".jpg", ".webp")],
            key=lambda p: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.name)],
        )
        found = [f"/images/avatars/{p.name}" for p in files]
    for item in _build_extra_avatars():
        if len(found) >= 24:
            break
        found.append(item)
    return found


AVATARS = _discover_avatars()
DEFAULT_AVATAR = AVATARS[0]


def storage_dir() -> Path:
    storage = os.getenv("FLET_APP_STORAGE_DATA")
    if storage:
        base = Path(storage)
        base.mkdir(parents=True, exist_ok=True)
        return base
    return Path(".")


# ---------------- texto ----------------
def txt(text: str, size: float = 14, color: str = T.INK, bold: bool = False,
        titulo: bool = False, leve: bool = False, **kw) -> ft.Text:
    family = "Titulo" if titulo else ("CorpoBold" if bold else ("CorpoLeve" if leve else "Corpo"))
    return ft.Text(text, size=size * T.scale(), color=color, font_family=family, **kw)


# ---------------- formas ----------------
def border(width: float = 2.5, color: str = T.INK) -> ft.Border:
    side = ft.BorderSide(width, color)
    return ft.Border(top=side, right=side, bottom=side, left=side)


def pad(l: float = 0, t: float = 0, r: float = 0, b: float = 0) -> ft.Padding:
    return ft.Padding(left=l, top=t, right=r, bottom=b)


def pad_all(v: float) -> ft.Padding:
    return pad(v, v, v, v)


def hard_shadow(dy: float = 4, color: str = T.INK) -> list[ft.BoxShadow]:
    return [ft.BoxShadow(spread_radius=0, blur_radius=0, color=color, offset=ft.Offset(0, dy))]


def card(content: ft.Control, bg: str = T.BRANCO, radius: float = 24, padding: float = 16,
         shadow: bool = True, on_click: Callable | None = None, width: float | None = None) -> ft.Container:
    return ft.Container(
        content=content, bgcolor=bg, border_radius=radius, padding=pad_all(padding),
        border=border(), shadow=hard_shadow(4) if shadow else None,
        on_click=on_click, width=width,
    )


def chip(text: str, bg: str = T.AMARELO, fg: str = T.INK) -> ft.Container:
    return ft.Container(
        content=txt(text, 11, fg, bold=True),
        bgcolor=bg, border_radius=20, border=border(2),
        padding=pad(10, 3, 10, 3),
    )


def duo_icon(icon=ft.Icons.STAR_ROUNDED, bg: str = T.VERDE_CLARO, fg: str = T.INK, size: float = 46) -> ft.Container:
    return ft.Container(
        content=ft.Icon(icon, color=fg, size=size * 0.56),
        width=size,
        height=size,
        bgcolor=bg,
        border_radius=size * 0.32,
        border=border(2.5),
        shadow=hard_shadow(2),
        alignment=ft.Alignment(0, 0),
    )


def duo_badge(
    first=None,
    second=None,
    bg: str = T.AMARELO,
    fg: str = T.INK,
    icon=None,
    size: float = 52,
    **kwargs,
) -> ft.Container:
    if "color" in kwargs and isinstance(kwargs["color"], str):
        bg = kwargs["color"]

    text: str | None = None
    if isinstance(second, str) and second.startswith("#"):
        bg = second
        icon = first
    elif second is not None:
        icon = first
        text = str(second)
    elif first is not None:
        if hasattr(first, "value"):
            icon = first
        else:
            text = str(first)

    if text is None and icon is not None:
        return duo_icon(icon, bg=bg, fg=fg, size=size)

    fs = size if size < 28 else 12
    row: list[ft.Control] = []
    if icon is not None and hasattr(icon, "value"):
        row.append(ft.Icon(icon, color=fg, size=fs + 4))
    if text:
        row.append(txt(text, fs, fg, bold=True))
    return ft.Container(
        content=ft.Row(row, spacing=5, tight=True, alignment=ft.MainAxisAlignment.CENTER),
        bgcolor=bg,
        border_radius=20,
        border=border(2),
        padding=pad(12, 5, 12, 5),
        shadow=hard_shadow(2),
    )


def big_button(label: str, on_click: Callable, bg: str = T.VERDE, fg: str = T.INK,
               icon: str | None = None, expand: bool | int = False) -> ft.Container:
    row: list[ft.Control] = []
    if icon:
        row.append(ft.Icon(icon, color=fg, size=22))
    row.append(txt(label, 15, fg, bold=True))
    return ft.Container(
        content=ft.Row(row, alignment=ft.MainAxisAlignment.CENTER, spacing=6, tight=True),
        bgcolor=bg, border_radius=18, border=border(),
        padding=pad(14, 12, 14, 12), shadow=hard_shadow(4),
        on_click=on_click, expand=expand, alignment=ft.Alignment(0, 0),
    )


def round_btn(icon: str, on_click: Callable, bg: str = T.BRANCO, size: float = 40) -> ft.Container:
    return ft.Container(
        content=ft.Icon(icon, color=T.INK, size=20), width=size, height=size,
        bgcolor=bg, border_radius=size / 2, border=border(2.5),
        alignment=ft.Alignment(0, 0), on_click=on_click,
    )


def toggle(options: list[tuple[str, str]], selected: str, on_pick: Callable[[str], None],
           colors: dict[str, str] | None = None) -> ft.Container:
    items = []
    for key, label in options:
        on = key == selected
        items.append(ft.Container(
            content=txt(label, 13, T.INK if on else T.CINZA, bold=True),
            bgcolor=(colors or {}).get(key, T.AMARELO) if on else None,
            border_radius=20, border=border(2) if on else None,
            padding=pad(14, 7, 14, 7), alignment=ft.Alignment(0, 0), expand=True,
            on_click=lambda e, k=key: on_pick(k),
        ))
    return ft.Container(
        content=ft.Row(items, spacing=4), bgcolor=T.alpha(T.INK, 0.06),
        border_radius=26, padding=pad_all(4),
    )


# ---------------- imagens ----------------
def image(src: str, width: float | None = None, height: float | None = None) -> ft.Image:
    return ft.Image(src=src, width=width, height=height, fit=_FIT.CONTAIN)


def mascot(mood: str = "feliz", height: float = 140) -> ft.Image:
    """mood: feliz | pergunta | comemora | dorme"""
    return image(f"/images/mascote/{mood}.svg", height=height, width=height * 200 / 300)


def avatar_src(path: str | None) -> str:
    if path and (path.startswith("/images/") or path.startswith("data:") or os.path.isfile(path)):
        return path
    return DEFAULT_AVATAR


def avatar(path: str | None, size: float = 56, selected: bool = False,
           on_click: Callable | None = None) -> ft.Container:
    src = avatar_src(path)
    is_foto = not src.startswith("/images/") and not src.startswith("data:image/svg+xml")
    img = ft.Image(
        src=src,
        width=size,
        height=size,
        fit=_FIT.COVER if is_foto else _FIT.CONTAIN,
        border_radius=size / 2,
    )
    return ft.Container(
        content=img,
        width=size + 8,
        height=size + 8,
        border_radius=(size + 8) / 2,
        bgcolor=T.VERDE_CLARO if selected else T.BRANCO,
        border=border(4, T.VERDE if selected else T.INK),
        alignment=ft.Alignment(0, 0),
        on_click=on_click,
    )


def med_icon(med: Medication, size: float = 52) -> ft.Container:
    key = LEGACY_ICONS.get(med.icon, med.icon)
    inner: ft.Control = (image(f"/icons/{key}.svg", size * 0.62, size * 0.62)
                         if key in ICON_KEYS else txt(med.icon or "💊", size * 0.5))
    return ft.Container(
        content=inner, width=size, height=size, border_radius=size * 0.32,
        bgcolor=T.alpha(med.color, 0.35), border=border(2.5),
        alignment=ft.Alignment(0, 0),
    )


def routine_icon(item: RoutineExam, size: float = 52) -> ft.Container:
    eh_exame = item.kind == "exame"
    ic = ft.Icons.BIOTECH_ROUNDED if eh_exame else ft.Icons.MEDICAL_SERVICES_ROUNDED
    bg = T.VERDE_CLARO if eh_exame else T.CEU
    return ft.Container(
        content=ft.Icon(ic, size=size * 0.56, color=T.INK),
        width=size,
        height=size,
        border_radius=size * 0.32,
        bgcolor=bg,
        border=border(2.5),
        alignment=ft.Alignment(0, 0),
    )


# ---------------- feedback ----------------
def snack(page: ft.Page, msg: str, bg: str = T.VERDE) -> None:
    sb = ft.SnackBar(
        content=ft.Text(msg, font_family="CorpoBold", color=T.BRANCO if bg != T.AMARELO else T.INK),
        bgcolor=bg, duration=1800, behavior=ft.SnackBarBehavior.FLOATING,
    )
    if hasattr(page, "show_dialog"):
        page.show_dialog(sb)
    elif hasattr(page, "open"):
        page.open(sb)
    else:
        page.snack_bar = sb
        sb.open = True
        page.update()


def section_title(text: str) -> ft.Control:
    return txt(text, 12, T.CINZA, bold=True)
