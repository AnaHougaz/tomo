"""Tela inicial de cadastro do Tomô? — pede apenas o nome."""
from __future__ import annotations

from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.components.ui import big_button, card, mascot, txt
from tomo.models.user import User


class OnboardingScreen:
    def __init__(self, on_done: Callable[[User], None], existing_user: User | None = None) -> None:
        self.on_done = on_done
        self.existing_user = existing_user

        borda = ft.OutlineInputBorder(border_radius=16, side=ft.BorderSide(2.5, T.INK))
        borda_focus = ft.OutlineInputBorder(border_radius=16, side=ft.BorderSide(2.5, T.VERDE))
        self.nome_field = ft.TextField(
            label="Como você gostaria de ser chamado(a)?",
            value=existing_user.name if existing_user else "",
            hint_text="Ex: Ana",
            bgcolor=T.BRANCO,
            border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus},
            text_size=16,
            on_submit=self._concluir,
        )

    def build(self) -> ft.Control:
        topo = card(
            ft.Column(
                [
                    mascot("feliz", 140),
                    txt("Oi! Eu sou o Tomô", 28, T.VERDE, titulo=True),
                    txt(
                        "Vou te ajudar a cuidar dos seus remédios, exames e consultas com leveza.",
                        14,
                        T.INK,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
            bg=T.BRANCO,
            radius=26,
            padding=20,
        )

        return ft.Column(
            [
                ft.Container(height=12),
                topo,
                ft.Container(height=4),
                self.nome_field,
                ft.Container(height=6),
                big_button(
                    "Salvar e continuar!" if self.existing_user else "Começar agora!",
                    self._concluir,
                    T.VERDE,
                    T.BRANCO,
                    ft.Icons.CHECK_ROUNDED,
                ),
            ],
            spacing=12,
        )

    def _concluir(self, e=None) -> None:
        nome = (self.nome_field.value or "").strip()
        if not nome:
            self.nome_field.error_text = "Digite seu nome para continuar."
            self.nome_field.update()
            return
        self.nome_field.error_text = None
        self.nome_field.update()

        user = User(
            name=nome,
            avatar_path=self.existing_user.avatar_path if self.existing_user else None,
            track_meds=True,
            track_exams=True,
            track_water=False,
            track_exercise=False,
        )
        self.on_done(user)
