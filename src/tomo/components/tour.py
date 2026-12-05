"""Tour de primeira vez: balão do Tomô + seta tracejada apontando para cada parte do app."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import flet as ft
import flet.canvas as cv

from tomo import theme as T
from tomo.components.ui import big_button, border, hard_shadow, mascot, pad, storage_dir, txt

TOUR_FLAG = "tour_v2.done"      # mudou o tour? troque o v1 por v2 e todo mundo vê de novo

# ---- calibragem (px): se a seta errar o alvo em algum aparelho, ajuste aqui ----
TOP_SAFE = 47            # espaço do topo (relógio/notch)
NAV_Y_FROM_BOTTOM = 100  # altura do centro dos ícones do menu, contada de baixo pra cima
BUBBLE_H = 300           # altura fixa do balão quando ele aponta para algo (era 250: letra maior)
BUBBLE_H_CENTRO = 250    # altura estimada do balão sem alvo (ele se ajusta ao conteúdo)
ARROW_LEN = 92           # comprimento da seta entre o balão e o alvo
DASH = [10, 8]           # traços (tamanho, espaço) — "separados mas pertinho"

# ---- tamanhos de letra do balão (o txt() ainda multiplica pelo tamanho de letra do Perfil) ----
FS_TITULO = 27           # era 24
FS_TEXTO = 17            # era 13
FS_PULAR = 15            # era 13


def tour_visto() -> bool:
    return (storage_dir() / TOUR_FLAG).exists()


def marcar_tour_visto() -> None:
    (storage_dir() / TOUR_FLAG).write_text("ok")


# ---------------------------------------------------------------- alvos (cx, cy, largura, altura)
def alvo_progresso(W, H):
    return (W / 2, TOP_SAFE + 24 + 20 + 80 + 10 + 54, W - 40, 108)


def alvo_hero(W, H):
    return (W / 2, TOP_SAFE + 24 + 20 + 80 + 10 + 108 + 20 + 160 + 10 + 115, W - 40, 230)


def alvo_nav(i):
    return lambda W, H: (20 + (i + .5) * (W - 40) / 5, H - NAV_Y_FROM_BOTTOM, 62, 62)


@dataclass
class Passo:
    titulo: str
    texto: str
    humor: str = "feliz"
    alvo: Callable | None = None
    lado: str = "abaixo"        # balão 'abaixo' ou 'acima' do alvo
    botao: str = "Próximo"


PASSOS = [
    Passo("Oi! Eu sou o Tomô", "Bora dar uma voltinha rápida pelo app? Leva menos de um minutinho.",
          "feliz", None, botao="Bora!"),
    Passo("Seu dia", "Aqui você vê quantos remédios já tomou hoje. A barrinha vai enchendo.",
          "feliz", alvo_progresso, "abaixo"),
    Passo("Tomô?", "Na hora do remédio eu pergunto. Tomou? Toca em Tomei! Não tomou? Toca em Não, sem estresse.",
          "pergunta", alvo_hero, "acima"),
    Passo("Cadastrar remédio", "Toca no + para cadastrar: nome, dose, horários, ícone e cor.",
          "feliz", alvo_nav(2), "acima"),
    Passo("Meus remédios", "Aqui ficam todos eles. Dá para editar, pausar ou apagar.",
          "feliz", alvo_nav(1), "acima"),
    Passo("Histórico", "Veja a semana ou o mês de calendário. Verde: tomou tudo. Amarelo: tomou parte. Vermelho: esqueceu.",
          "feliz", alvo_nav(3), "acima"),
    Passo("Perfil", "Troque sua foto ou carinha, o nome e o tamanho da letra.",
          "feliz", alvo_nav(4), "acima"),
    Passo("Lembretes", "Na hora certa eu aviso. Segure a notificação para ver os botões Tomei e Não tomei.",
          "dorme", None),
    Passo("Pronto!", "Agora é com você. Bora cuidar de você?", "comemora", None, botao="Começar!"),
]


# ---------------------------------------------------------------- geometria (função pura)
def geometria(passo: Passo, W: float, H: float) -> dict:
    """Posição do balão, do anel e da seta. Separada do Flet para poder testar/desenhar."""
    g: dict = {"bubble_top": None, "ring": None, "curve": None, "head": None}
    if passo.alvo is None:
        g["bubble_top"] = (H - BUBBLE_H_CENTRO) / 2
        return g
    cx, cy, w, h = passo.alvo(W, H)
    g["ring"] = (cx - w / 2 - 6, cy - h / 2 - 6, w + 12, h + 12, min(w, h) / 2 + 6)
    if passo.lado == "abaixo":
        top = cy + h / 2 + ARROW_LEN
        top = min(top, H - BUBBLE_H - 12)
        sy, ey = top - 4, cy + h / 2 + 10
    else:
        top = cy - h / 2 - ARROW_LEN - BUBBLE_H
        top = max(top, TOP_SAFE + 8)
        sy, ey = top + BUBBLE_H + 4, cy - h / 2 - 10
    g["bubble_top"] = top
    sx = min(max(cx, 60), W - 60)
    ex = cx
    bend = 58 if cx < W / 2 + 10 else -58           # a curva faz um arco, sempre para dentro da tela
    dy = ey - sy
    c1 = (sx + bend, sy + dy * .22)
    c2 = (ex + bend, ey - dy * .30)
    g["curve"] = ((sx, sy), c1, c2, (ex, ey))
    ang = math.atan2(ey - c2[1], ex - c2[0])
    g["head"] = [(ex - 17 * math.cos(ang + s * .52), ey - 17 * math.sin(ang + s * .52)) for s in (-1, 1)]
    return g


# ---------------------------------------------------------------- Flet
class Tour:
    def __init__(self, page: ft.Page, on_end: Callable | None = None) -> None:
        self.page = page
        self.on_end = on_end
        self.i = 0
        self.layer = ft.Stack(expand=True)

    def start(self) -> None:
        self.i = 0
        self.page.overlay.append(self.layer)
        self._render()

    def _size(self) -> tuple[float, float]:
        return float(self.page.width or 400), float(self.page.height or 820)

    def _render(self) -> None:
        W, H = self._size()
        p = PASSOS[self.i]
        g = geometria(p, W, H)
        amarelo = T.AMARELO
        tracejado = ft.Paint(style=ft.PaintingStyle.STROKE, stroke_width=4, color=amarelo,
                             stroke_cap=ft.StrokeCap.ROUND, stroke_dash_pattern=DASH)
        solido = ft.Paint(style=ft.PaintingStyle.STROKE, stroke_width=4.5, color=amarelo,
                          stroke_cap=ft.StrokeCap.ROUND, stroke_join=ft.StrokeJoin.ROUND)
        shapes = []
        if g["ring"]:
            x, y, w, h, r = g["ring"]
            shapes.append(cv.Rect(x, y, w, h, border_radius=r,
                                  paint=ft.Paint(style=ft.PaintingStyle.FILL, color=T.alpha(T.BRANCO, .16))))
            shapes.append(cv.Rect(x, y, w, h, border_radius=r, paint=tracejado))
        if g["curve"]:
            s, c1, c2, e = g["curve"]
            shapes.append(cv.Path([cv.Path.MoveTo(*s), cv.Path.CubicTo(c1[0], c1[1], c2[0], c2[1], e[0], e[1])],
                                  paint=tracejado))
            h1, h2 = g["head"]
            shapes.append(cv.Path([cv.Path.MoveTo(*h1), cv.Path.LineTo(*e), cv.Path.LineTo(*h2)], paint=solido))

        ultimo = self.i == len(PASSOS) - 1
        # sem alvo (primeiro, "Lembretes" e último): o balão se ajusta ao conteúdo e o botão
        # fica logo abaixo do mascote, sem vão no meio
        compacto = p.alvo is None

        dots = ft.Row([ft.Container(width=18 if k == self.i else 7, height=7, border_radius=4,
                                    bgcolor=T.VERDE if k == self.i else T.alpha(T.INK, .18))
                       for k in range(len(PASSOS))], spacing=3, tight=True)
        pular = (ft.Container(content=txt("Pular", FS_PULAR, T.CINZA, bold=True), padding=pad(4, 8, 8, 8),
                              on_click=lambda e: self._finish())
                 if not ultimo else ft.Container(width=1))

        texto = ft.Column(
            [txt(p.titulo, FS_TITULO, T.VERDE, titulo=True), txt(p.texto, FS_TEXTO)],
            spacing=4, expand=True, tight=compacto,
            scroll=None if compacto else ft.ScrollMode.AUTO)
        topo = ft.Row([mascot(p.humor, 96), texto],
                      vertical_alignment=ft.CrossAxisAlignment.START, spacing=10, expand=not compacto)
        rodape = ft.Row([pular, dots,
                         big_button(p.botao, lambda e: self._next(), T.VERDE, T.BRANCO,
                                    ft.Icons.ARROW_FORWARD_ROUNDED if not ultimo else ft.Icons.CHECK_ROUNDED)],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER)
        corpo = ft.Column([topo, rodape], spacing=14 if compacto else 8, tight=compacto)

        balao = ft.Container(content=corpo, left=20, top=g["bubble_top"], width=W - 40,
                             height=None if compacto else BUBBLE_H,
                             bgcolor=T.BRANCO, border_radius=26, border=border(), padding=pad(14, 12, 14, 12),
                             shadow=hard_shadow(5))
        self.layer.controls = [
            ft.Container(expand=True, bgcolor=T.alpha(T.INK, .62), on_click=lambda e: None),
            cv.Canvas(shapes=shapes, width=W, height=H, left=0, top=0),
            balao,
        ]
        self.page.update()

    def _next(self) -> None:
        if self.i >= len(PASSOS) - 1:
            self._finish()
        else:
            self.i += 1
            self._render()

    def _finish(self) -> None:
        marcar_tour_visto()
        try:
            self.page.overlay.remove(self.layer)
        except ValueError:
            pass
        self.page.update()
        if self.on_end:
            self.on_end()