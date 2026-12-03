"""Classe principal do Tomô?."""
from datetime import datetime

import flet as ft


class TomoApp:
    def __init__(self) -> None:
        self.page: ft.Page | None = None
        self._selected_index = 0

    def build(self, page: ft.Page) -> None:
        self.page = page
        page.title = "Tomô?"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.padding = 0
        page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN_400)

        # Conteúdo que muda conforme a aba
        self.content = ft.Container(expand=True, padding=20)
        self._show_home()

        # Barra inferior
        page.navigation_bar = ft.NavigationBar(
            selected_index=0,
            on_change=self._on_nav_change,
            destinations=[
                ft.NavigationDestination(icon=ft.Icons.HOME_OUTLINED, selected_icon=ft.Icons.HOME, label="Início"),
                ft.NavigationDestination(icon=ft.Icons.LIST_ALT_OUTLINED, selected_icon=ft.Icons.LIST_ALT, label="Histórico"),
                ft.NavigationDestination(icon=ft.Icons.SPA_OUTLINED, selected_icon=ft.Icons.SPA, label="Progresso"),
                ft.NavigationDestination(icon=ft.Icons.PERSON_OUTLINE, selected_icon=ft.Icons.PERSON, label="Perfil"),
            ],
        )

        page.add(self.content)

    # ------- navegação -------
    def _on_nav_change(self, e: ft.ControlEvent) -> None:
        self._selected_index = e.control.selected_index
        handlers = [self._show_home, self._show_history, self._show_progress, self._show_profile]
        handlers[self._selected_index]()

    # ------- telas (placeholders) -------
    def _greeting(self) -> str:
        h = datetime.now().hour
        nome = "Ana"  # TODO: puxar do perfil
        if 5 <= h < 12:
            return f"Bom dia, {nome}! ☀️"
        if 12 <= h < 18:
            return f"Boa tarde, {nome}! 🌷"
        return f"Boa noite, {nome}! 🌙"

    def _show_home(self) -> None:
        self.content.content = ft.Column(
            [
                ft.Text(self._greeting(), size=28, weight=ft.FontWeight.BOLD),
                ft.Text("Vamos cuidar de você hoje?", size=16, color=ft.Colors.GREY_700),
                ft.Container(height=20),
                ft.Text("SEUS CUIDADOS DE HOJE", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                ft.ProgressBar(value=0.4, color=ft.Colors.GREEN_400, bgcolor=ft.Colors.GREEN_100),
                ft.Text("2 de 5 confirmados", size=14, color=ft.Colors.GREY_700),
            ],
            spacing=12,
        )
        if self.page:
            self.page.update()

    def _show_history(self) -> None:
        self.content.content = ft.Text("📋 Histórico — em construção")
        if self.page:
            self.page.update()

    def _show_progress(self) -> None:
        self.content.content = ft.Text("🌷 Meu progresso — em construção")
        if self.page:
            self.page.update()

    def _show_profile(self) -> None:
        self.content.content = ft.Text("👤 Perfil — em construção")
        if self.page:
            self.page.update()