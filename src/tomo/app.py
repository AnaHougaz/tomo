"""Classe principal do Tomô?."""
from __future__ import annotations

from datetime import date, datetime

import flet as ft

from tomo.models.medication import DoseConfirmation, Medication
from tomo.services.database import Database
from tomo.services.schedule import day_summary, doses_for_date
from tomo.services.seed import seed_if_empty


class TomoApp:
    def __init__(self, db: Database | None = None) -> None:
        self.db = db or Database("tomo.db")
        self.page: ft.Page | None = None
        self._selected_index = 0

    def build(self, page: ft.Page) -> None:
        self.page = page
        page.title = "Tomô?"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.padding = 0
        page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN_400)

        # Garante que existe um usuário para saudar
        self.user = seed_if_empty(self.db)

        self.content = ft.Container(expand=True, padding=20)
        self._show_home()

        page.navigation_bar = ft.NavigationBar(
            selected_index=0,
            on_change=self._on_nav_change,
            destinations=[
                ft.NavigationDestination(icon=ft.Icons.HOME_OUTLINED,
                                          selected_icon=ft.Icons.HOME, label="Início"),
                ft.NavigationDestination(icon=ft.Icons.LIST_ALT_OUTLINED,
                                          selected_icon=ft.Icons.LIST_ALT, label="Histórico"),
                ft.NavigationDestination(icon=ft.Icons.SPA_OUTLINED,
                                          selected_icon=ft.Icons.SPA, label="Progresso"),
                ft.NavigationDestination(icon=ft.Icons.PERSON_OUTLINE,
                                          selected_icon=ft.Icons.PERSON, label="Perfil"),
            ],
        )

        page.add(self.content)

    # ------- navegação -------
    def _on_nav_change(self, e: ft.ControlEvent) -> None:
        self._selected_index = e.control.selected_index
        handlers = [self._show_home, self._show_history, self._show_progress, self._show_profile]
        handlers[self._selected_index]()

    # ------- saudação -------
    def _greeting(self) -> str:
        h = datetime.now().hour
        nome = self.user.first_name
        if 5 <= h < 12:
            return f"Bom dia, {nome}! ☀️"
        if 12 <= h < 18:
            return f"Boa tarde, {nome}! 🌷"
        return f"Boa noite, {nome}! 🌙"

    # ------- tela Início -------
    def _show_home(self) -> None:
        today = date.today()
        meds = self.db.list_medications(self.user.id)
        start = datetime.combine(today, datetime.min.time())
        end = datetime.combine(today, datetime.max.time())
        confirmations = self.db.list_confirmations_between(self.user.id, start, end)

        summary = day_summary(meds, confirmations, today)
        doses = doses_for_date(meds, today)

        cards: list[ft.Control] = []
        for med, scheduled in doses:
            conf = self.db.get_confirmation(med.id, scheduled)
            cards.append(self._medication_card(med, scheduled, conf))

        if not cards:
            cards.append(ft.Text("Nenhum medicamento cadastrado ainda.", color=ft.Colors.GREY_600))

        self.content.content = ft.Column(
            scroll=ft.ScrollMode.AUTO,
            spacing=14,
            controls=[
                ft.Text(self._greeting(), size=28, weight=ft.FontWeight.BOLD),
                ft.Text("Vamos cuidar de você hoje?", size=16, color=ft.Colors.GREY_700),
                ft.Container(height=8),
                ft.Text("SEUS CUIDADOS DE HOJE",
                        size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                ft.ProgressBar(value=summary["progress"],
                                color=ft.Colors.GREEN_400,
                                bgcolor=ft.Colors.GREEN_100),
                ft.Text(f"{summary['confirmed']} de {summary['total']} confirmados",
                        size=14, color=ft.Colors.GREY_700),
                ft.Container(height=8),
                ft.Text("PRÓXIMOS HORÁRIOS",
                        size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                *cards,
            ],
        )
        if self.page:
            self.page.update()

    def _medication_card(
        self, med: Medication, scheduled: datetime, conf: DoseConfirmation | None
    ) -> ft.Control:
        status = conf.status if conf else "pending"

        if status == "confirmed":
            action = ft.Text("✓ Confirmado", color=ft.Colors.GREEN_700,
                             weight=ft.FontWeight.BOLD)
        else:
            action = ft.ElevatedButton(
                "Já tomei ✓",
                on_click=lambda e, m=med, s=scheduled: self._on_confirm(m, s),
            )

        return ft.Card(
            content=ft.Container(
                padding=14,
                bgcolor=ft.Colors.with_opacity(0.15, med.color),
                border_radius=12,
                content=ft.Row(
                    [
                        ft.Text(med.icon, size=28),
                        ft.Column(
                            [
                                ft.Text(med.display_name,
                                        weight=ft.FontWeight.BOLD),
                                ft.Text(scheduled.strftime("%H:%M"),
                                        size=12, color=ft.Colors.GREY_700),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        action,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ),
        )

    def _on_confirm(self, med: Medication, scheduled: datetime) -> None:
        self.db.confirm_dose(med.id, scheduled)
        self._show_home()

    # ------- telas placeholders -------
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