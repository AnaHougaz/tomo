# src/tomo/screens/onboarding.py
import flet as ft
from tomo import theme as T
from tomo.components.ui import avatar, big_button, txt, card, AVATARS
from tomo.models.user import User

class OnboardingScreen:
    def __init__(self, on_finish):
        self.on_finish = on_finish
        self.nome_field = ft.TextField(
            label="Como podemos te chamar?",
            border_radius=18,
            border_color=T.INK,
            border_width=2.5,
            bgcolor=T.BRANCO,
        )
        self.avatar_selecionado = AVATARS[0]
        self.avatares_row = ft.Row(wrap=True, spacing=8, alignment=ft.MainAxisAlignment.CENTER)

    def build(self) -> ft.Control:
        self._render_avatares()
        return ft.Column(
            [
                txt("Bem-vindo(a) ao Tomô?", 32, titulo=True),
                txt("Um jeito simples de lembrar seus remédios.", 14, T.CINZA),
                ft.Container(height=20),
                self.nome_field,
                ft.Container(height=20),
                txt("Escolha seu avatar", 16, bold=True),
                self.avatares_row,
                ft.Container(height=30),
                big_button("Começar", self._finalizar, T.VERDE, T.BRANCO, ft.Icons.CHECK_ROUNDED),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        )

    def _render_avatares(self):
        self.avatares_row.controls = [
            avatar(path, 60, selected=(path == self.avatar_selecionado), on_click=lambda e, p=path: self._selecionar_avatar(p))
            for path in AVATARS
        ]

    def _selecionar_avatar(self, path):
        self.avatar_selecionado = path
        self._render_avatares()
        self.avatares_row.update()

    def _finalizar(self, e):
        nome = (self.nome_field.value or "").strip()
        if not nome:
            self.nome_field.error_text = "Ops, precisamos de um nome!"
            self.nome_field.update()
            return
        user = User(name=nome, avatar_path=self.avatar_selecionado)
        self.on_finish(user)