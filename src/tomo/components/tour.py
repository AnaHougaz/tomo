"""Tour guiado de boas-vindas do Tomô?."""
from __future__ import annotations

import flet as ft

from tomo import theme as T
from tomo.components.ui import big_button, border, chip, duo_icon, mascot, pad, storage_dir, txt

PASSOS_TOUR = [
    (
        "Bem-vindo ao Tomô!",
        "Seu companheiro para lembrar de remédios, exames e consultas sem complicação.",
        "feliz",
        ft.Icons.FAVORITE_ROUNDED,
        T.VERDE_CLARO,
    ),
    (
        "Tela Início",
        "Aqui aparece o próximo cuidado do dia. Toque em Tomei! ou Fiz! para confirmar.",
        "pergunta",
        ft.Icons.HOME_ROUNDED,
        T.AMARELO,
    ),
    (
        "Botão + (Adicionar)",
        "Use o botão verde no centro da barra para cadastrar remédios, exames ou consultas.",
        "feliz",
        ft.Icons.ADD_CIRCLE_ROUNDED,
        T.VERDE,
    ),
    (
        "Cuidados e Histórico",
        "Gerencie seus horários na aba Meus Cuidados e veja tudo no calendário do Histórico.",
        "feliz",
        ft.Icons.CALENDAR_MONTH_ROUNDED,
        T.CEU,
    ),
    (
        "Ofensiva e Recompensas",
        "Cada dose tomada aumenta sua ofensiva, dá XP, gemas e desbloqueia troféus no Perfil!",
        "comemora",
        ft.Icons.EMOJI_EVENTS_ROUNDED,
        T.LARANJA,
    ),
]


def _flag_path():
    return storage_dir() / ".tomo_tour_visto"


def tour_visto() -> bool:
    return _flag_path().exists()


def marcar_tour_visto() -> None:
    try:
        _flag_path().write_text("1", encoding="utf-8")
    except Exception:
        pass


class Tour:
    def __init__(self, page: ft.Page | None) -> None:
        self.page = page
        self._step = 0
        self._box = ft.Container(width=320)
        self._dialog = ft.AlertDialog(
            content=self._box,
            bgcolor=T.BRANCO,
            shape=ft.RoundedRectangleBorder(radius=28),
        )

    def start(self) -> None:
        if not self.page:
            return
        self._step = 0
        self._box.content = self._build_step()
        if hasattr(self.page, "show_dialog"):
            self.page.show_dialog(self._dialog)
        elif hasattr(self.page, "open"):
            self.page.open(self._dialog)
        else:
            self.page.dialog = self._dialog
            self._dialog.open = True
            self.page.update()

    def _build_step(self) -> ft.Control:
        titulo, desc, mood, icone, cor = PASSOS_TOUR[self._step]
        total = len(PASSOS_TOUR)
        ultimo = self._step == total - 1

        dots = ft.Row(
            [
                ft.Container(
                    width=18 if i == self._step else 8,
                    height=8,
                    border_radius=4,
                    bgcolor=T.VERDE if i == self._step else T.alpha(T.INK, 0.2),
                )
                for i in range(total)
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=5,
        )

        topo = ft.Row(
            [
                chip(f"{self._step + 1} de {total}", T.AMARELO, T.INK),
                ft.Container(
                    content=txt("Pular", 12, T.CINZA, bold=True),
                    padding=pad(8, 4, 8, 4),
                    on_click=self._fechar,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        botoes: list[ft.Control] = []
        if self._step > 0:
            botoes.append(
                ft.Container(
                    content=ft.Icon(ft.Icons.ARROW_BACK_ROUNDED, color=T.INK, size=22),
                    width=48,
                    height=48,
                    bgcolor=T.BRANCO,
                    border_radius=16,
                    border=border(2.5),
                    alignment=ft.Alignment(0, 0),
                    on_click=self._anterior,
                )
            )

        botoes.append(
            big_button(
                "Começar!" if ultimo else "Próximo",
                self._fechar if ultimo else self._proximo,
                T.VERDE,
                T.BRANCO,
                ft.Icons.CHECK_ROUNDED if ultimo else ft.Icons.ARROW_FORWARD_ROUNDED,
                expand=True,
            )
        )

        return ft.Column(
            [
                topo,
                mascot(mood, 110),
                duo_icon(icone, bg=cor, fg=T.INK, size=50),
                txt(titulo, 21, T.VERDE, titulo=True, text_align=ft.TextAlign.CENTER),
                txt(desc, 13, T.INK, text_align=ft.TextAlign.CENTER),
                ft.Container(height=2),
                dots,
                ft.Container(height=4),
                ft.Row(botoes, spacing=8),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            tight=True,
        )

    def _proximo(self, e=None) -> None:
        if self._step < len(PASSOS_TOUR) - 1:
            self._step += 1
            self._box.content = self._build_step()
            self._box.update()

    def _anterior(self, e=None) -> None:
        if self._step > 0:
            self._step -= 1
            self._box.content = self._build_step()
            self._box.update()

    def _fechar(self, e=None) -> None:
        marcar_tour_visto()
        if not self.page:
            return
        if hasattr(self.page, "pop_dialog"):
            self.page.pop_dialog()
        elif hasattr(self.page, "close"):
            self.page.close(self._dialog)
        else:
            self._dialog.open = False
            self.page.update()
