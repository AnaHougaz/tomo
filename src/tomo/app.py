"""Classe principal do Tomô?."""
from __future__ import annotations

from datetime import date, datetime, timedelta

import flet as ft

from tomo.models.medication import DoseConfirmation, Medication
from tomo.services.database import Database
from tomo.services.schedule import day_summary, doses_between, doses_for_date
from tomo.services.seed import seed_if_empty

WEEKDAYS_PT = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
MONTHS_ABBR_PT = ["", "jan", "fev", "mar", "abr", "mai", "jun",
                  "jul", "ago", "set", "out", "nov", "dez"]

class TomoApp:
    def __init__(self, db: Database | None = None) -> None:
        self.db = db or Database("tomo.db")
        self.page: ft.Page | None = None
        self._selected_index = 0
        self._history_period = "day"      # "day" | "week" | "month"
        self._history_query = ""

        # persistentes para não perder foco/seleção ao re-renderizar
        self._history_search = ft.TextField(
            hint_text="Buscar medicamento",
            prefix_icon=ft.Icons.SEARCH,
            on_change=self._on_search_change,
            border_radius=24,
            dense=True,
        )
        self._history_segments = ft.SegmentedButton(
            selected={"day"},
            allow_multiple_selection=False,
            on_change=self._on_period_change,
            segments=[
                ft.Segment(value="day", label=ft.Text("Hoje")),
                ft.Segment(value="week", label=ft.Text("Semana")),
                ft.Segment(value="month", label=ft.Text("Mês")),
            ],
        )

    # ---------- build ----------
    def build(self, page: ft.Page) -> None:
        self.page = page
        page.title = "Tomô?"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.padding = 0
        page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN_400)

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

    def _on_nav_change(self, e: ft.ControlEvent) -> None:
        self._selected_index = e.control.selected_index
        handlers = [self._show_home, self._show_history,
                    self._show_progress, self._show_profile]
        handlers[self._selected_index]()

    # ---------- saudação ----------
    def _greeting(self) -> str:
        h = datetime.now().hour
        nome = self.user.first_name
        if 5 <= h < 12:
            return f"Bom dia, {nome}! ☀️"
        if 12 <= h < 18:
            return f"Boa tarde, {nome}! 🌷"
        return f"Boa noite, {nome}! 🌙"

    # ---------- Início ----------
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
            cards.append(ft.Text("Nenhum medicamento cadastrado ainda.",
                                  color=ft.Colors.GREY_600))

        self.content.content = ft.Column(
            scroll=ft.ScrollMode.AUTO, spacing=14,
            controls=[
                ft.Text(self._greeting(), size=28, weight=ft.FontWeight.BOLD),
                ft.Text("Vamos cuidar de você hoje?", size=16,
                        color=ft.Colors.GREY_700),
                ft.Container(height=8),
                ft.Text("SEUS CUIDADOS DE HOJE", size=12,
                        weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                ft.ProgressBar(value=summary["progress"],
                                color=ft.Colors.GREEN_400,
                                bgcolor=ft.Colors.GREEN_100),
                ft.Text(f"{summary['confirmed']} de {summary['total']} confirmados",
                        size=14, color=ft.Colors.GREY_700),
                ft.Container(height=8),
                ft.Text("PRÓXIMOS HORÁRIOS", size=12,
                        weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                *cards,
            ],
        )
        self._update()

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
                                ft.Text(med.display_name, weight=ft.FontWeight.BOLD),
                                ft.Text(scheduled.strftime("%H:%M"),
                                        size=12, color=ft.Colors.GREY_700),
                            ],
                            spacing=2, expand=True,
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

    # ---------- Histórico ----------
    def _on_period_change(self, e: ft.ControlEvent) -> None:
        self._history_period = next(iter(e.control.selected))
        self._show_history()

    def _on_search_change(self, e: ft.ControlEvent) -> None:
        self._history_query = e.control.value or ""
        self._show_history()

    def _history_range(self) -> tuple[date, date]:
        today = date.today()
        if self._history_period == "day":
            return today, today
        if self._history_period == "week":
            # domingo passado (início da semana atual)
            sunday = today - timedelta(days=(today.weekday() + 1) % 7)
            return sunday, sunday + timedelta(days=6)
        # mês: do dia 1 ao último dia
        start = today.replace(day=1)
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        return start, next_month - timedelta(days=1)

    def _show_history(self) -> None:
        start_day, end_day = self._history_range()
        start = datetime.combine(start_day, datetime.min.time())
        end = datetime.combine(end_day, datetime.max.time())

        meds = self.db.list_medications(self.user.id, only_active=False)
        doses = doses_between(meds, start, end)

        if self._history_query:
            q = self._history_query.lower()
            doses = [(m, s) for m, s in doses if q in m.name.lower()]

        by_day: dict[date, list[tuple[Medication, datetime]]] = {}
        for med, sched in doses:
            by_day.setdefault(sched.date(), []).append((med, sched))

        # dias exibidos, sempre em ordem cronológica (1 → 31)
        if self._history_period == "month":
            total = (end_day - start_day).days + 1
            display_days = [start_day + timedelta(days=i) for i in range(total)]
        elif self._history_period == "week":
            display_days = [start_day + timedelta(days=i) for i in range(7)]
        else:
            display_days = [start_day]

        sections: list[ft.Control] = []
        for day in display_days:
            day_items = sorted(by_day.get(day, []), key=lambda x: x[1])
            if not day_items and self._history_period != "month":
                continue
            sections.append(self._day_header(day))
            if not day_items:
                sections.append(ft.Container(
                    padding=ft.padding.only(left=40, bottom=6),
                    content=ft.Text("sem registros", size=11,
                                    color=ft.Colors.GREY_400, italic=True),
                ))
            for med, sched in day_items:
                conf = self.db.get_confirmation(med.id, sched)
                sections.append(self._history_item(med, sched, conf))

        if not sections:
            sections = [ft.Container(
                padding=20,
                content=ft.Text("Nada por aqui ainda 🌱",
                                color=ft.Colors.GREY_600, size=14),
            )]

        self.content.content = ft.Column(
            scroll=ft.ScrollMode.AUTO, spacing=10,
            controls=[
                ft.Text("SEU HISTÓRICO", size=12,
                        weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                self._history_search,
                self._history_segments,
                ft.Container(height=4),
                *sections,
            ],
        )
        self._update()

    def _day_header(self, day: date) -> ft.Control:
        today = date.today()
        if self._history_period == "day" and day == today:
            label = "Hoje"
        elif self._history_period == "day" and day == today - timedelta(days=1):
            label = "Ontem"
        else:
            label = f"{WEEKDAYS_PT[day.weekday()]} {day.day} de {MONTHS_ABBR_PT[day.month]}"

        return ft.Container(
            padding=ft.padding.only(top=8, bottom=4),
            content=ft.Text(label, size=14,
                            weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_800),
        )

    def _history_item(
        self, med: Medication, scheduled: datetime,
        conf: DoseConfirmation | None,
    ) -> ft.Control:
        now = datetime.now()
        if conf and conf.status == "confirmed":
            detail = f"Tomado às {conf.confirmed_at.strftime('%H:%M')}"
            symbol, color = "✓", ft.Colors.GREEN_700
        elif conf and conf.status == "skipped":
            detail = "Pulado"
            symbol, color = "—", ft.Colors.ORANGE_700
        elif scheduled > now:
            detail = f"Previsto para {scheduled.strftime('%H:%M')}"
            symbol, color = "◷", ft.Colors.GREY_600
        else:
            detail = f"Previsto para {scheduled.strftime('%H:%M')}"
            symbol, color = "○", ft.Colors.GREY_600

        return ft.Container(
            padding=12,
            bgcolor=ft.Colors.GREY_50,
            border_radius=10,
            content=ft.Row(
                [
                    ft.Text(med.icon, size=22),
                    ft.Column(
                        [
                            ft.Text(med.display_name, weight=ft.FontWeight.BOLD, size=14),
                            ft.Text(detail, size=12, color=color),
                        ],
                        spacing=2, expand=True,
                    ),
                    ft.Text(symbol, size=20, color=color),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    # ---------- Meu progresso ----------
    def _show_progress(self) -> None:
        today = date.today()
        week_start = today - timedelta(days=6)
        start = datetime.combine(week_start, datetime.min.time())
        end = datetime.combine(today, datetime.max.time())

        meds = self.db.list_medications(self.user.id, only_active=False)
        all_doses = doses_between(meds, start, end)
        confs = self.db.list_confirmations_between(self.user.id, start, end)
        conf_by_key = {(c.medication_id, c.scheduled_at): c for c in confs}

        days = [week_start + timedelta(days=i) for i in range(7)]
        daily_total = {d: 0 for d in days}
        daily_confirmed = {d: 0 for d in days}
        for med, sched in all_doses:
            d = sched.date()
            if d in daily_total:
                daily_total[d] += 1
                c = conf_by_key.get((med.id, sched))
                if c and c.status == "confirmed":
                    daily_confirmed[d] += 1

        total_confirmed = sum(daily_confirmed.values())
        days_with_records = sum(1 for d in days if daily_confirmed[d] > 0)

        # bolinhas estilo "esta semana"
        dots: list[ft.Control] = []
        for d in days:
            total = daily_total[d]
            confirmed = daily_confirmed[d]
            if total == 0:
                symbol, color = "·", ft.Colors.GREY_400
            elif confirmed == total:
                symbol, color = "●", ft.Colors.GREEN_500
            elif confirmed > 0:
                symbol, color = "◐", ft.Colors.GREEN_300
            else:
                symbol, color = "○", ft.Colors.GREY_400
            dots.append(ft.Column(
                [
                    ft.Text(d.strftime("%d"), size=11, color=ft.Colors.GREY_600),
                    ft.Text(symbol, size=20, color=color),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ))
        dots_row = ft.Row(dots, alignment=ft.MainAxisAlignment.SPACE_AROUND)

        # barras por dia (Segunda, Terça...)
        day_names = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta",
                     "Sábado", "Domingo"]
        bars: list[ft.Control] = []
        for d in days:
            total = daily_total[d]
            confirmed = daily_confirmed[d]
            fraction = confirmed / total if total else 0
            bar_w = int(fraction * 140)
            bars.append(ft.Row(
                [
                    ft.Text(day_names[d.weekday()], width=80, size=13,
                            color=ft.Colors.GREY_700),
                    ft.Container(
                        width=140, height=12,
                        bgcolor=ft.Colors.GREY_200,
                        border_radius=6,
                        content=ft.Container(
                            width=bar_w, height=12,
                            bgcolor=ft.Colors.GREEN_400,
                            border_radius=6,
                        ),
                    ),
                    ft.Text(str(confirmed), width=30, size=12,
                            color=ft.Colors.GREY_600),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ))

        if total_confirmed == 0:
            msg = "Quando quiser, começamos juntas 🌷"
        elif days_with_records >= 5:
            msg = "Que semana linda! Sua constância floresce 🌱"
        else:
            msg = "Sua rotina em acompanhamento, no seu tempo 🌷"

        self.content.content = ft.Column(
            scroll=ft.ScrollMode.AUTO, spacing=16,
            controls=[
                ft.Text("MEU PROGRESSO 🌱", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("Últimos 7 dias", size=14, color=ft.Colors.GREY_600),
                dots_row,
                ft.Container(height=8),
                ft.Text("CONFIRMAÇÕES POR DIA", size=12,
                        weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                *bars,
                ft.Container(height=8),
                ft.Text("SEU RESUMO", size=12,
                        weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                ft.Card(
                    content=ft.Container(
                        padding=16,
                        content=ft.Column(
                            [
                                ft.Text(f"💊 {total_confirmed} confirmações",
                                         size=15),
                                ft.Text(f"📅 {days_with_records} dias com registros",
                                         size=15),
                                ft.Text(msg, size=14,
                                         color=ft.Colors.GREEN_700,
                                         weight=ft.FontWeight.BOLD),
                            ],
                            spacing=8,
                        ),
                    ),
                ),
            ],
        )
        self._update()

    def _show_profile(self) -> None:
        avatar = ft.CircleAvatar(
            content=ft.Text(self.user.first_name[0].upper() if self.user.name else "?",
                            size=28, color=ft.Colors.WHITE),
            radius=36,
            bgcolor=ft.Colors.GREEN_500,
        )

        name_field = ft.TextField(
            label="Seu nome",
            value=self.user.name,
            border_radius=12,
            on_change=self._on_name_change,
        )

        notif_switch = ft.Switch(
            label="Lembretes ativos",
            value=self.user.notifications_enabled,
            on_change=self._on_notif_change,
        )

        font_slider = ft.Slider(
            min=0.85, max=1.30, divisions=9,
            value=self.user.font_scale,
            label="{value}×",
            on_change=self._on_font_change,
        )

        self.content.content = ft.Column(
            scroll=ft.ScrollMode.AUTO, spacing=16,
            controls=[
                ft.Text("SEU PERFIL 👤", size=12,
                        weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                ft.Row(
                    [
                        avatar,
                        ft.Column(
                            [
                                ft.Text(self.user.name or "Sem nome", size=20,
                                        weight=ft.FontWeight.BOLD),
                                ft.Text("Conta local · dados no seu celular",
                                        size=12, color=ft.Colors.GREY_600),
                            ],
                            spacing=2,
                        ),
                    ],
                    spacing=16,
                ),
                ft.Container(height=8),
                ft.Text("CONTA", size=12,
                        weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                name_field,
                ft.Container(height=8),
                ft.Text("PREFERÊNCIAS", size=12,
                        weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                notif_switch,
                ft.Text("Tamanho da fonte", size=13, color=ft.Colors.GREY_700),
                font_slider,
                ft.Container(height=8),
                ft.Text("SOBRE", size=12,
                        weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_600),
                ft.Text("Tomô? v0.1 · feito com cuidado 🌷", size=13),
                ft.Text("Seus dados ficam apenas no seu celular. Nada sai sem você escolher.",
                        size=12, color=ft.Colors.GREY_600),
            ],
        )
        self._update()


    def _on_name_change(self, e: ft.ControlEvent) -> None:
        new_name = (e.control.value or "").strip()
        if new_name and new_name != self.user.name:
            self.user.name = new_name
            self.db.update_user(self.user)


    def _on_notif_change(self, e: ft.ControlEvent) -> None:
        self.user.notifications_enabled = e.control.value
        self.db.update_user(self.user)


    def _on_font_change(self, e: ft.ControlEvent) -> None:
        self.user.font_scale = e.control.value
        self.db.update_user(self.user)

    # # ---------- Perfil (placeholder) ----------
    # def _show_profile(self) -> None:
    #     self.content.content = ft.Text("👤 Perfil — em construção")
    #     self._update()

    # ---------- util ----------
    def _update(self) -> None:
        if self.page:
            self.page.update()