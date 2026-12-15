"""Sistema de gamificação do Tomô?: barra superior, modal com confetes/fogos e troféus."""
from __future__ import annotations

import base64
import math
from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.components.ui import big_button, border, card, chip, duo_icon, hard_shadow, mascot, pad, txt
from tomo.models.user import User

_FIT = getattr(ft, "BoxFit", None) or getattr(ft, "ImageFit")


def _celebracao_svg() -> str:
    """Gera animação SVG com fogos de artifício estourando e confetes caindo."""
    partes: list[str] = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 310 340">',
    ]

    # 1. Fogos de artifício (3 explosões radiais no topo)
    fogos = [
        (58, 66, "#FFCA28", "#FF7043", "0s", "1.6s"),
        (252, 58, "#EC407A", "#29B6F6", "0.35s", "1.75s"),
        (155, 38, "#43A047", "#AB47BC", "0.7s", "1.65s"),
        (92, 118, "#29B6F6", "#FFCA28", "1.05s", "1.8s"),
        (222, 114, "#FF7043", "#66BB6A", "0.5s", "1.7s"),
    ]
    for cx, cy, cor1, cor2, begin, dur in fogos:
        raios: list[str] = []
        for idx in range(12):
            ang = math.radians(idx * 30)
            x1, y1 = math.cos(ang) * 7, math.sin(ang) * 7
            x2, y2 = math.cos(ang) * 26, math.sin(ang) * 26
            px, py = math.cos(ang) * 33, math.sin(ang) * 33
            cor = cor1 if idx % 2 == 0 else cor2
            raios.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{cor}" stroke-width="3" stroke-linecap="round"/>'
            )
            raios.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.6" fill="{cor}"/>'
            )

        partes.append(
            f'<g transform="translate({cx},{cy})">'
            f'<g>'
            f'<circle cx="0" cy="0" r="5" fill="{cor1}"/>'
            f'{"".join(raios)}'
            f'<animateTransform attributeName="transform" type="scale" '
            f'values="0.15;1.15;1.35" keyTimes="0;0.7;1" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.15;0.72;1" '
            f'dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
            f'</g>'
            f'</g>'
        )

    # 2. Confetes coloridos caindo e girando
    cores_confete = ["#43A047", "#FFCA28", "#29B6F6", "#F06292", "#FF7043", "#AB47BC", "#66BB6A"]
    for i in range(28):
        x = 12 + ((i * 37) % 286)
        cor = cores_confete[i % len(cores_confete)]
        dur_c = f"{2.1 + (i % 5) * 0.35:.2f}s"
        begin_c = f"-{(i * 0.29) % 2.4:.2f}s"
        drift = 14 if i % 2 == 0 else -14
        rot_dir = 360 if i % 2 == 0 else -360

        if i % 3 == 0:
            forma = f'<rect x="-4" y="-2.5" width="8" height="5" rx="1.5" fill="{cor}"/>'
        elif i % 3 == 1:
            forma = f'<circle cx="0" cy="0" r="3.5" fill="{cor}"/>'
        else:
            forma = f'<polygon points="0,-4.5 4,0 0,4.5 -4,0" fill="{cor}"/>'

        partes.append(
            f'<g>'
            f'<g>'
            f'{forma}'
            f'<animateTransform attributeName="transform" type="rotate" '
            f'from="0 0 0" to="{rot_dir} 0 0" dur="{1.2 + (i % 4) * 0.3:.2f}s" repeatCount="indefinite"/>'
            f'</g>'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{x},-12; {x + drift},170; {x - drift // 2},355" '
            f'dur="{dur_c}" begin="{begin_c}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.95;0.95;0" keyTimes="0;0.85;1" '
            f'dur="{dur_c}" begin="{begin_c}" repeatCount="indefinite"/>'
            f'</g>'
        )

    partes.append("</svg>")
    b64 = base64.b64encode("".join(partes).encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def barra_duolingo(
    user: User,
    on_chest_click: Callable | None = None,
    chest_ready: bool = False,
) -> ft.Control:
    ofensiva = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED, color=T.LARANJA, size=28),
                txt(f"{user.streak_days}", 16, T.INK, bold=True),
            ],
            spacing=5,
            tight=True,
        ),
        bgcolor=T.BRANCO,
        border_radius=18,
        border=border(2.5),
        shadow=hard_shadow(3),
        padding=pad(12, 9, 12, 9),
    )

    gemas = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.DIAMOND_ROUNDED, color=T.AZUL, size=27),
                txt(f"{user.gems}", 16, T.INK, bold=True),
            ],
            spacing=5,
            tight=True,
        ),
        bgcolor=T.BRANCO,
        border_radius=18,
        border=border(2.5),
        shadow=hard_shadow(3),
        padding=pad(12, 9, 12, 9),
    )

    nivel = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.BOLT_ROUNDED, color=T.VERDE_ESC, size=28),
                txt(f"Nv.{user.level}", 16, T.INK, bold=True),
            ],
            spacing=4,
            tight=True,
        ),
        bgcolor=T.VERDE_CLARO,
        border_radius=18,
        border=border(2.5),
        shadow=hard_shadow(3),
        padding=pad(12, 9, 12, 9),
    )

    bau = ft.Container(
        content=ft.Row(
            [
                ft.Icon(
                    ft.Icons.CARD_GIFTCARD_ROUNDED,
                    color=T.INK if chest_ready else T.CINZA,
                    size=28,
                ),
                txt("Baú!" if chest_ready else "Baú", 15, T.INK if chest_ready else T.CINZA, bold=True),
            ],
            spacing=5,
            tight=True,
        ),
        bgcolor=T.AMARELO if chest_ready else T.BRANCO,
        border_radius=18,
        border=border(2.5, T.INK if chest_ready else T.CINZA),
        shadow=hard_shadow(3) if chest_ready else None,
        padding=pad(12, 9, 12, 9),
        on_click=on_chest_click if chest_ready else None,
    )

    return ft.Row(
        [ofensiva, gemas, nivel, bau],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        spacing=6,
    )


def mostrar_tela_recompensa(
    page: ft.Page | None,
    titulo_recompensa: str,
    xp_ganho: int = 15,
    gemas_ganhas: int = 5,
    icone: str = ft.Icons.EMOJI_EVENTS_ROUNDED,
    cor_icone: str = T.AMARELO,
    subtitulo: str | None = None,
) -> None:
    if not page:
        return

    def fechar(e=None):
        if hasattr(page, "pop_dialog"):
            page.pop_dialog()
        else:
            dialog.open = False
            page.update()

    conteudo = ft.Column(
        [
            mascot("comemora", 120),
            duo_icon(icone, bg=cor_icone, fg=T.INK, size=56),
            txt(titulo_recompensa, 22, T.VERDE, titulo=True, text_align=ft.TextAlign.CENTER),
            txt(subtitulo or "Continue cuidando de você!", 13, T.CINZA, text_align=ft.TextAlign.CENTER),
            ft.Row(
                [
                    chip(f"+{xp_ganho} XP", T.AMARELO, T.INK),
                    chip(f"+{gemas_ganhas} Gemas", T.CEU, T.INK),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=10,
            ),
            ft.Container(height=6),
            big_button("Continuar!", fechar, T.VERDE, T.BRANCO, ft.Icons.CHECK_ROUNDED),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=8,
        tight=True,
    )

    painel = ft.Stack(
        controls=[
            ft.Image(src=_celebracao_svg(), width=310, height=340, fit=_FIT.COVER),
            ft.Container(
                content=conteudo,
                width=310,
                padding=pad(6, 8, 6, 8),
                alignment=ft.Alignment(0, 0),
            ),
        ],
        width=310,
    )

    dialog = ft.AlertDialog(
        content=painel,
        bgcolor=T.BRANCO,
        shape=ft.RoundedRectangleBorder(radius=28),
    )

    if hasattr(page, "show_dialog"):
        page.show_dialog(dialog)
    else:
        page.dialog = dialog
        dialog.open = True
        page.update()


def _lista_trofeus(total_doses: int, streak_days: int, total_exames: int = 0):
    return [
        ("Primeiro Passo", "1 dose tomada", total_doses >= 1, ft.Icons.MEDICATION_ROUNDED, T.VERDE_CLARO),
        ("Semana Invicta", "7 dias seguidos", streak_days >= 7, ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED, T.AMARELO),
        ("30 Doses", "30 doses confirmadas", total_doses >= 30, ft.Icons.STAR_ROUNDED, T.CEU),
        ("Mestre da Saúde", "100 doses tomadas", total_doses >= 100, ft.Icons.WORKSPACE_PREMIUM_ROUNDED, T.LARANJA),
        ("Check-up em Dia", "1 exame/consulta feito", total_exames >= 1, ft.Icons.BIOTECH_ROUNDED, T.VERDE),
        ("Foco Total", "30 dias seguidos", streak_days >= 30, ft.Icons.EMOJI_EVENTS_ROUNDED, T.ROXO),
    ]


def contar_trofeus(total_doses: int, streak_days: int, total_exames: int = 0) -> tuple[int, int]:
    trofeus = _lista_trofeus(total_doses, streak_days, total_exames)
    desbloqueados = sum(1 for _, _, ok, _, _ in trofeus if ok)
    return desbloqueados, len(trofeus)


def grade_trofeus(total_doses: int, streak_days: int, total_exames: int = 0) -> ft.Control:
    trofeus = _lista_trofeus(total_doses, streak_days, total_exames)

    linhas: list[ft.Control] = []
    for idx in range(0, len(trofeus), 2):
        par = trofeus[idx : idx + 2]
        row_cards: list[ft.Control] = []
        for titulo, desc, desbloqueado, icone, cor in par:
            row_cards.append(
                card(
                    ft.Column(
                        [
                            duo_icon(
                                icone if desbloqueado else ft.Icons.LOCK_OUTLINE_ROUNDED,
                                bg=cor if desbloqueado else T.alpha(T.INK, 0.08),
                                fg=T.INK if desbloqueado else T.CINZA,
                                size=52,
                            ),
                            txt(titulo, 14, T.INK if desbloqueado else T.CINZA, bold=True, text_align=ft.TextAlign.CENTER),
                            txt(desc, 11, T.INK if desbloqueado else T.CINZA, text_align=ft.TextAlign.CENTER),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=4,
                    ),
                    bg=T.BRANCO if desbloqueado else T.alpha(T.BRANCO, 0.7),
                    padding=12,
                    radius=20,
                    shadow=desbloqueado,
                )
            )
            row_cards[-1].expand = True
        linhas.append(ft.Row(row_cards, spacing=10))

    return ft.Column(linhas, spacing=10)
