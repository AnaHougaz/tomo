"""Sistema de gamificação do Tomô?: barra superior, modal com confetes/fogos nativos e troféus."""
from __future__ import annotations

import asyncio
import math
from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.components.ui import big_button, border, card, chip, duo_icon, hard_shadow, mascot, pad, txt
from tomo.models.user import User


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

    ativo = {"rodando": True}

    def fechar(e=None):
        ativo["rodando"] = False
        if hasattr(page, "pop_dialog"):
            page.pop_dialog()
        else:
            dialog.open = False
            page.update()

    cores = ["#43A047", "#FFCA28", "#29B6F6", "#F06292", "#FF7043", "#AB47BC"]
    fogos_centros = [(56, 62), (248, 56), (152, 36)]
    particulas_fogo: list[tuple[ft.Container, float, float, float, float]] = []

    for f_idx, (cx, cy) in enumerate(fogos_centros):
        for r_idx in range(8):
            ang = math.radians(r_idx * 45)
            dx = math.cos(ang) * 34
            dy = math.sin(ang) * 34
            cor = cores[(f_idx + r_idx) % len(cores)]
            p = ft.Container(
                width=7,
                height=7,
                border_radius=4,
                bgcolor=cor,
                left=cx,
                top=cy,
                opacity=0.0,
                scale=0.3,
                animate_position=ft.Animation(650, ft.AnimationCurve.EASE_OUT),
                animate_opacity=ft.Animation(650, ft.AnimationCurve.EASE_OUT),
                animate_scale=ft.Animation(650, ft.AnimationCurve.EASE_OUT),
            )
            particulas_fogo.append((p, cx, cy, dx, dy))

    confetes: list[tuple[ft.Container, float, float, float]] = []
    for i in range(20):
        x0 = 14 + ((i * 39) % 280)
        y0 = -10 - (i % 4) * 18
        y1 = 270 + (i % 5) * 14
        drift = 18 if i % 2 == 0 else -18
        c = ft.Container(
            width=8 if i % 2 == 0 else 6,
            height=5 if i % 2 == 0 else 6,
            border_radius=2 if i % 2 == 0 else 4,
            bgcolor=cores[i % len(cores)],
            left=x0,
            top=y0,
            opacity=0.95,
            rotate=ft.Rotate(angle=(i % 6) * 0.5),
            animate_position=ft.Animation(1100 + (i % 4) * 180, ft.AnimationCurve.EASE_IN_OUT),
            animate_opacity=ft.Animation(1100, ft.AnimationCurve.EASE_IN),
        )
        confetes.append((c, x0, y0, y1 + drift * 0))
        confetes[-1] = (c, x0, y0, y1)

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
            *[p for p, _, _, _, _ in particulas_fogo],
            *[c for c, _, _, _ in confetes],
            ft.Container(
                content=conteudo,
                width=310,
                padding=pad(6, 8, 6, 8),
                alignment=ft.Alignment(0, 0),
            ),
        ],
        width=310,
        height=345,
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

    async def _animar():
        try:
            for _ in range(3):
                if not ativo["rodando"]:
                    break
                for p, cx, cy, _, _ in particulas_fogo:
                    p.left, p.top, p.opacity, p.scale = cx, cy, 1.0, 0.3
                for idx, (c, x0, y0, _) in enumerate(confetes):
                    c.left, c.top, c.opacity = x0, y0, 0.95
                painel.update()

                await asyncio.sleep(0.06)
                if not ativo["rodando"]:
                    break

                for p, cx, cy, dx, dy in particulas_fogo:
                    p.left, p.top, p.opacity, p.scale = cx + dx, cy + dy, 0.0, 1.25
                for idx, (c, x0, _, y1) in enumerate(confetes):
                    drift = 16 if idx % 2 == 0 else -16
                    c.left, c.top, c.opacity = x0 + drift, y1, 0.1
                painel.update()

                await asyncio.sleep(1.15)
        except Exception:
            pass

    page.run_task(_animar)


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
