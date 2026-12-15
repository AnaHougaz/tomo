"""Semana (tira de 7 dias) e mês (calendário de papel) do histórico."""
from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.components.ui import border, card, hard_shadow, pad, txt

WEEKDAY_LETTERS = ["D", "S", "T", "Q", "Q", "S", "S"]
MONTHS_PT = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho",
             "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]

STATUS_FILL = {"full": T.VERDE, "partial": T.AMARELO, "missed": T.ROSA}


def week_start(d: date) -> date:
    """Domingo da semana de `d`."""
    return d - timedelta(days=(d.weekday() + 1) % 7)


def _bubble(
    d: date,
    status: str,
    selected: bool,
    today: date,
    size: float,
    on_pick: Callable[[date], None],
    has_routine: bool = False,
) -> ft.Control:
    fill = STATUS_FILL.get(status)
    is_today = d == today
    text_color = T.BRANCO if status in ("full", "missed") else T.INK
    if status in ("future", "none", "pending"):
        text_color = T.INK if (status != "none" or has_routine) else T.CINZA

    bg_circle = fill or (T.CEU if has_routine else (T.BRANCO if status in ("future", "pending") else None))
    tem_borda = selected or is_today or fill or has_routine or status in ("future", "pending")

    circle = ft.Container(
        content=txt(str(d.day), 15 if size > 38 else 13, text_color, bold=True),
        width=size,
        height=size,
        border_radius=size / 2,
        bgcolor=bg_circle,
        border=border(3 if selected else 2) if tem_borda else None,
        shadow=hard_shadow(3) if selected else None,
        alignment=ft.Alignment(0, 0),
        on_click=lambda e, x=d: on_pick(x),
    )

    if not has_routine:
        return circle

    badge = ft.Container(
        width=10,
        height=10,
        border_radius=5,
        bgcolor=T.AZUL,
        border=border(1.5, T.BRANCO),
        right=0,
        bottom=0,
    )
    return ft.Stack([circle, badge], width=size, height=size)


def week_strip(
    start: date,
    statuses: dict[date, str],
    selected: date,
    today: date,
    on_pick: Callable[[date], None],
    routine_days: set[date] | None = None,
) -> ft.Control:
    rdays = routine_days or set()
    cols = []
    for i in range(7):
        d = start + timedelta(days=i)
        cols.append(ft.Column(
            [txt(WEEKDAY_LETTERS[i], 12, T.ROSA if i == 0 else T.CINZA, bold=True),
             _bubble(d, statuses.get(d, "none"), d == selected, today, 38, on_pick, has_routine=(d in rdays))],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6, expand=True,
        ))
    return card(ft.Row(cols, spacing=0), padding=12)


def month_paper(
    year: int,
    month: int,
    statuses: dict[date, str],
    selected: date,
    today: date,
    on_pick: Callable[[date], None],
    routine_days: set[date] | None = None,
) -> ft.Control:
    rdays = routine_days or set()
    color = T.MONTH_COLORS[month - 1]
    on_dark = color in (T.AZUL, T.ROSA, T.VERDE, T.VERDE_ESC, T.ROXO, T.LARANJA)
    head_fg = T.BRANCO if on_dark else T.INK

    rings = ft.Row(
        [ft.Container(width=16, height=16, border_radius=8, bgcolor=T.CREME, border=border(2.5))
         for _ in range(3)],
        alignment=ft.MainAxisAlignment.SPACE_AROUND,
    )
    header = ft.Container(
        content=ft.Column(
            [rings, ft.Container(height=4),
             txt(MONTHS_PT[month].capitalize(), 30, head_fg, titulo=True),
             txt(str(year), 13, head_fg, bold=True)],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0,
        ),
        bgcolor=color, padding=pad(10, 14, 10, 12),
        border_radius=ft.BorderRadius(top_left=20, top_right=20, bottom_left=0, bottom_right=0),
    )
    letters = ft.Row(
        [ft.Container(txt(l, 12, T.ROSA if i == 0 else T.CINZA, bold=True),
                      expand=True, alignment=ft.Alignment(0, 0)) for i, l in enumerate(WEEKDAY_LETTERS)],
        spacing=0,
    )
    rows: list[ft.Control] = [letters]
    for week in calendar.Calendar(firstweekday=6).monthdatescalendar(year, month):
        cells = []
        for d in week:
            if d.month != month:
                cells.append(ft.Container(expand=True, height=40))
            else:
                cells.append(ft.Container(
                    content=_bubble(d, statuses.get(d, "none"), d == selected, today, 34, on_pick, has_routine=(d in rdays)),
                    expand=True, height=40, alignment=ft.Alignment(0, 0)))
        rows.append(ft.Row(cells, spacing=0))
    body = ft.Container(content=ft.Column(rows, spacing=2), padding=pad(8, 10, 8, 10))

    return ft.Container(
        content=ft.Column([header, body], spacing=0),
        bgcolor=T.BRANCO, border_radius=22, border=border(2.5),
        shadow=hard_shadow(5),
    )


def legend() -> ft.Control:
    def dot(c, label):
        return ft.Row([ft.Container(width=14, height=14, border_radius=7, bgcolor=c, border=border(2)),
                       txt(label, 11, T.CINZA, bold=True)], spacing=5, tight=True)
    return ft.Row(
        [
            dot(T.VERDE, "tomou tudo"),
            dot(T.AMARELO, "tomou parte"),
            dot(T.ROSA, "esqueceu"),
            dot(T.AZUL, "exame / consulta"),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=12,
        wrap=True,
    )
