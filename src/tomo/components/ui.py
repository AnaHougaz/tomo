"""Peças reutilizáveis de interface do Tomô? (compatível com Flet 0.28 e 1.x)."""
from __future__ import annotations

import os
from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.models.medication import Medication

_FIT = getattr(ft, "BoxFit", None) or getattr(ft, "ImageFit")

ICON_KEYS = {"redondo", "capsula", "gotas", "sol", "lua", "xarope", "coracao", "folha"}
LEGACY_ICONS = {"💊": "capsula", "🌞": "sol", "🌙": "lua", "💧": "gotas", "❤️": "coracao"}
AVATARS = [f"/images/avatars/avatar_{i}.svg" for i in range(1, 7)]
DEFAULT_AVATAR = AVATARS[0]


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
    """Sombra 'sólida' (sem blur): dá o ar de adesivo/papel recortado."""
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
    """Seletor em pílula (Dia | Semana | Mês)."""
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
    if path and (path.startswith("/images/") or os.path.isfile(path)):
        return path
    return DEFAULT_AVATAR


def avatar(path: str | None, size: float = 56, selected: bool = False,
           on_click: Callable | None = None) -> ft.Container:
    return ft.Container(
        content=image(avatar_src(path), size, size),
        width=size + 8, height=size + 8, border_radius=(size + 8) / 2,
        border=border(4, T.AZUL) if selected else None,
        alignment=ft.Alignment(0, 0), on_click=on_click,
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


# ---------------- feedback ----------------
def snack(page: ft.Page, msg: str, bg: str = T.VERDE) -> None:
    sb = ft.SnackBar(
        content=ft.Text(msg, font_family="CorpoBold", color=T.BRANCO if bg != T.AMARELO else T.INK),
        bgcolor=bg, duration=1800, behavior=ft.SnackBarBehavior.FLOATING,
    )
    if hasattr(page, "show_dialog"):      # Flet 1.x
        page.show_dialog(sb)
    elif hasattr(page, "open"):           # Flet 0.2x
        page.open(sb)
    else:
        page.snack_bar = sb
        sb.open = True
        page.update()


def section_title(text: str) -> ft.Control:
    return txt(text, 12, T.CINZA, bold=True)