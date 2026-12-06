"""Tomô? — app de lembrete de remédio."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import flet as ft
import flet_notifications as ftn

from tomo import theme as T
from tomo.components import calendario as cal
from tomo.components.ui import (AVATARS, avatar, big_button, border, card, chip,
                                hard_shadow, mascot, med_icon, pad, round_btn,
                                section_title, snack, toggle, txt)
from tomo.models.medication import DoseConfirmation, Medication
from tomo.models.user import User
from tomo.screens import MyMedicationsScreen, NewMedicationScreen, OnboardingScreen
from tomo.services.database import Database
from tomo.services.notification_actions import (
    ACTION_SNOOZE_5, ACTION_SNOOZE_10, ACTION_TAKEN, build_payload,
    parse_payload, snooze_minutes, snooze_notification_id)
from tomo.services.schedule import (current_streak, day_statuses, day_summary,
                                    doses_for_date)

# Compatibilidade com Flet 1.x
_FIT = getattr(ft, "BoxFit", None) or getattr(ft, "ImageFit")

WEEKDAYS_PT = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MONTHS_ABBR_PT = ["", "jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

FRASES = [
    "Bora cuidar de você hoje?", "Um passinho de cada vez, tá?",
    "Remedinho em dia, cabeça tranquila.", "Hoje o dia vai ser bom!",
    "Respira, toma e segue o baile.", "Cuidar de si também é trabalho.",
]

ACERTOS = ["Boa, {n}! Anotado!", "Isso aí, {n}!", "Show! Mais uma de boa.", "Arrasou, {n}!", "Fechou! Tá no jeito."]
NAO_TOMOU = ["Tudo bem, {n}. Anotei aqui.", "Sem stress! Anotado."]

NOTIF_TITLE = "Tomô? ⏰"
CANAL_ALARME = "tomo_alarme_v1"  # mudou o som? troque o v1 por v2
MASCOTE = Path(__file__).parent / "assets" / "images" / "mascote.png"  # opcional


class TomoApp:
    def __init__(self, db: Database | None = None) -> None:
        self.db = db or Database()
        self.page: ft.Page | None = None
        self.user: User | None = None
        self.notifications: ftn.Notifications | None = None  # criado em build()
        self._tab = 0
        self._filtro_meds = True
        self._hist_mode = "week"
        self._hist_sel = date.today()
        self._hist_query = ""
        self._hist_body = ft.Column(spacing=14)
        self.suggestions_box = ft.Column(spacing=4, visible=False)
        self.busca_field = None
        self.content = ft.Container()
        self.nav = ft.Container()

    def build(self, page: ft.Page) -> None:
        self.page = page
        # precisa ser criado com a página já existindo, para se registrar nela
        self.notifications = ftn.Notifications(
            on_action=self._on_notification_action,
            on_tap=self._on_notification_tap)
        page.title = "Tomô?"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.bgcolor = T.CREME
        page.padding = 0
        page.fonts = T.FONTS
        page.locale_configuration = ft.LocaleConfiguration(
            supported_locales=[ft.Locale("pt", "BR")],
            current_locale=ft.Locale("pt", "BR"),
        )
        page.theme = ft.Theme(color_scheme_seed=T.VERDE, font_family="Corpo")
        try:
            page.window.width, page.window.height = 400, 820
        except Exception:
            pass

        self.user = self.db.get_user()
        if self.user:
            T.set_scale(self.user.font_scale)

        self.content = ft.Container(expand=True, padding=pad(20, 20, 20, 0))
        self.nav = ft.Container(padding=pad(16, 6, 16, 12))

        if self.user:
            self._tab_change(0)
        else:
            self._show_onboarding()

        # --- FUNDO E CONTEÚDO ---
        # O Column com o conteúdo do app
        # SafeArea: afasta o app da câmera, barra de status e botões do Android
        shell = ft.SafeArea(
            content=ft.Column([self.content, self.nav], expand=True, spacing=0),
            expand=True,
        )

        # Container que preenche TUDO (expand=True) com a imagem de fundo.
        # Usamos JPG (e não SVG): DecorationImage usa o decodificador raster
        # do Flutter, que escala o JPG com COVER até as bordas da tela.
        fundo = ft.Container(
            expand=True,
            image=ft.DecorationImage(src="/images/wallpaper.jpg", fit=_FIT.COVER),
            content=ft.Stack(
                controls=[
                    # A onda no rodapé (posicionada absolutamente nas bordas)
                    ft.Container(
                        content=ft.Image(src="/images/onda.svg", width=400, fit=_FIT.CONTAIN),
                        bottom=-20, left=0, right=0,
                        alignment=ft.Alignment(0, 1)
                    ),
                    # O conteúdo do app fica por cima
                    # espaço fixo: topo desce, menu sobe (ajuste os dois números)
                    ft.Container(content=shell, padding=pad(0, 24, 0, 32),
                                 left=0, top=0, right=0, bottom=0)
                ],
                expand=True
            )
        )

        page.add(fundo)

        if self.user:
            page.run_task(self._iniciar_notificacoes)

    # ======================================================== notificações
    def _android(self) -> bool:
        """Canais, alarme exato e tela cheia só existem no Android."""
        return "android" in str(self.page.platform).lower()

    async def _iniciar_notificacoes(self) -> None:
        if self.page.web or not self.user or not self.user.notifications_enabled:
            return
        try:
            if not await self.notifications.request_permissions():
                return
            if self._android():
                await self._criar_canal()
                if not await self.notifications.can_schedule_exact_alarms():
                    await self.notifications.request_exact_alarm_permission()
                await self.notifications.request_full_screen_intent_permission()
            for med in self.db.list_medications(self.user.id, only_active=True):
                await self._agendar_medicamento(med)
        except Exception as e:
            print(f"[notificações] erro ao iniciar: {e!r}")

    async def _modo_agendamento(self):
        if not self._android():  # iOS não usa modo de agendamento
            return ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE
        if await self.notifications.can_schedule_exact_alarms():
            return ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE
        return ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE

    async def _criar_canal(self) -> None:
        if not self._android():
            return
        await self.notifications.create_channel(ftn.NotificationChannel(
            id=CANAL_ALARME, name="Alarme de remédio",
            importance=ftn.AndroidImportance.MAX,
            sound="tomo_alarme",
            audio_attributes_usage=ftn.AndroidAudioAttributesUsage.ALARM,
            vibration_pattern=[0, 800, 500, 800]))

    def _acoes_notificacao(self):
        """Botões da notificação, tocáveis direto na tela bloqueada.

        foreground=True de propósito: tocar no botão traz o app para a frente
        (no Android, o alarme em tela cheia já mostra sobre a tela bloqueada),
        e é isso que garante que o reagendamento rode na hora. Com
        foreground=False, o Flet só entrega o toque na próxima abertura do
        app — tarde demais para um lembrete de remédio.
        """
        return [
            ftn.NotificationAction(id=ACTION_SNOOZE_5, title="Adiar 5 min",
                                   foreground=True, cancel_notification=True),
            ftn.NotificationAction(id=ACTION_SNOOZE_10, title="Adiar 10 min",
                                   foreground=True, cancel_notification=True),
            ftn.NotificationAction(id=ACTION_TAKEN, title="Tomei",
                                   foreground=True, cancel_notification=True),
        ]

    def _opcoes_notificacao(self):
        mascote = (ftn.AndroidBytesBitmap(data=MASCOTE.read_bytes())
                   if MASCOTE.exists() else None)
        return ftn.NotificationOptions(
            android=ftn.AndroidOptions(
                channel=CANAL_ALARME,
                category=ftn.AndroidCategory.ALARM,
                visibility=ftn.AndroidVisibility.PUBLIC,  # aparece na tela bloqueada
                full_screen_intent=True,
                additional_flags=ftn.AndroidFlag.INSISTENT,  # toca até a pessoa agir
                large_icon=mascote),
            ios=ftn.DarwinOptions(
                interruption_level=ftn.DarwinInterruptionLevel.ACTIVE,
                present_banner=True, present_list=True, present_sound=True))

    async def _agendar_medicamento(self, med: Medication) -> None:
        if (self.page.web or not self.user.notifications_enabled
                or not med.active or not med.notifications_enabled):
            return
        try:
            now = datetime.now()  # sem fuso = horário do aparelho
            doses = [d for i in range(15)
                     for d in doses_for_date([med], now.date() + timedelta(days=i))]
            futuras = [quando for _, quando in doses if quando > now][:10]
            modo = await self._modo_agendamento()
            for idx, quando in enumerate(futuras):
                await self.notifications.schedule(
                    id=med.id * 1000 + idx, when=quando, title=NOTIF_TITLE,
                    body=f"Tá na hora do seu {med.name}"
                         + (f" ({med.dosage})" if med.dosage else "") + ".",
                    payload=build_payload(med.id, quando), schedule_mode=modo,
                    actions=self._acoes_notificacao(),
                    options=self._opcoes_notificacao())
        except Exception as e:
            print(f"[notificações] erro {med.name}: {e!r}")

    async def _cancelar_todas_notificacoes(self) -> None:
        try: await self.notifications.cancel_all()
        except Exception: pass

    async def _cancelar_notificacoes_medicamento(self, med: Medication) -> None:
        if self.page.web: return
        ids = [med.id * 1000 + idx for idx in range(10)]
        ids.append(snooze_notification_id(med.id))  # lembrete adiado
        for notif_id in ids:
            try: await self.notifications.cancel(notif_id)
            except Exception: pass

    def _med_por_id(self, med_id: int | None) -> Medication | None:
        if med_id is None or not self.user:
            return None
        for med in self.db.list_medications(self.user.id, only_active=False):
            if med.id == med_id:
                return med
        return None

    async def _agendar_adiamento(self, med: Medication, minutos: int,
                                  scheduled_at: datetime | None = None,
                                  snooze_count: int = 0) -> None:
        """Reagenda o lembrete para daqui a `minutos`, com os botões de novo."""
        if self.page.web or not med.notifications_enabled:
            return
        try:
            await self.notifications.schedule(
                id=snooze_notification_id(med.id),
                when=timedelta(minutes=minutos),
                title=NOTIF_TITLE,
                body=f"Tá na hora do seu {med.name} (adiado)",
                payload=build_payload(med.id, scheduled_at or datetime.now(),
                                      snooze_count + 1),
                schedule_mode=await self._modo_agendamento(),
                actions=self._acoes_notificacao(),
                options=self._opcoes_notificacao(),
            )
        except Exception as e:
            print(f"[notificações] erro ao adiar: {e!r}")

    def _on_notification_tap(self, e) -> None:
        if self.user:
            self._tab_change(0)

    async def _on_notification_action(self, e) -> None:
        """Toque num botão da notificação (inclusive na tela bloqueada)."""
        try:
            info = parse_payload(e.payload)
            med = self._med_por_id(info["med_id"])
            if med is None:
                return
            scheduled_at = info["scheduled_at"] or datetime.now()
            minutos = snooze_minutes(e.action_id)
            if minutos is not None:
                if e.id is not None:  # para o som insistente do alarme atual
                    try: await self.notifications.cancel(e.id)
                    except Exception: pass
                await self._agendar_adiamento(med, minutos, scheduled_at,
                                              info["snooze_count"])
                snack(self.page, f"Lembrete adiado por {minutos} minutos!", T.AMARELO)
            elif e.action_id == ACTION_TAKEN:
                self.db.confirm_dose(med.id, scheduled_at)
                for notif_id in (e.id, snooze_notification_id(med.id)):
                    if notif_id is not None:
                        try: await self.notifications.cancel(notif_id)
                        except Exception: pass
                snack(self.page, self._pick(ACERTOS), T.VERDE)
            else:
                return
            if self.user:
                self._tab_change(0)
        except Exception as ex:
            print(f"[notificações] erro na ação {getattr(e, 'action_id', '?')}: {ex!r}")

    # ======================================================== navegação
    def _tab_change(self, i: int) -> None:
        if not self.user: return
        if i == 2:
            self._show_new_medication()
            return

        self._tab = i
        self._render_nav()

        if i == 0: self._show_home()
        elif i == 1: self._show_medications()
        elif i == 3: self._show_history()
        elif i == 4: self._show_profile()

    def _render_nav(self) -> None:
        itens = [
            (ft.Icons.HOME_ROUNDED, "Início"),
            (ft.Icons.MEDICATION_ROUNDED, "Remédios"),
            (ft.Icons.ADD_ROUNDED, "Novo"),
            (ft.Icons.CALENDAR_MONTH_ROUNDED, "Histórico"),
            (ft.Icons.PERSON_ROUNDED, "Perfil"),
        ]
        botoes = []
        for i, (icon, label) in enumerate(itens):
            on = i == self._tab
            if i == 2:
                cor_bg = T.VERDE
                cor_fg = T.BRANCO
            else:
                cor_bg = T.VERDE_CLARO if on else None
                cor_fg = T.VERDE if on else T.CINZA

            # só o ícone: os textos não cabiam e quebravam de linha
            botoes.append(ft.Container(
                content=ft.Icon(icon, color=cor_fg, size=28),
                bgcolor=cor_bg, border_radius=16,
                padding=pad(12, 12, 12, 12),
                alignment=ft.Alignment(0, 0),
                tooltip=label,
                on_click=lambda e, k=i: self._tab_change(k), expand=True
            ))
        self.nav.content = ft.Container(
            content=ft.Row(botoes, alignment=ft.MainAxisAlignment.SPACE_AROUND),
            bgcolor=T.BRANCO, border_radius=30, padding=4, shadow=hard_shadow(2, T.alpha(T.INK, .1)),
            border=border(2, T.VERDE_CLARO)
        )

    def _put(self, controls: list[ft.Control], spacing: float = 14) -> None:
        # O conteúdo fica transparente para o wallpaper aparecer
        self.content.content = ft.Column(controls, scroll=ft.ScrollMode.AUTO, spacing=spacing, expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        self._update()

    def _update(self) -> None:
        if self.page: self.page.update()

    # ======================================================== onboarding
    def _show_onboarding(self) -> None:
        self.nav.content = None
        self._put([OnboardingScreen(self._finish_onboarding).build()], spacing=18)

    def _finish_onboarding(self, user: User) -> None:
        self.user = self.db.create_user(user)
        T.set_scale(self.user.font_scale)
        snack(self.page, f"Bem-vindo(a), {self.user.first_name}!", T.VERDE)
        self._tab_change(0)
        self.page.run_task(self._iniciar_notificacoes)

    # ======================================================== util
    def _saudacao(self) -> tuple[str, str]:
        h = datetime.now().hour
        oi = ("Bom dia" if 5 <= h < 12 else "Boa tarde" if 12 <= h < 18 else "Boa noite")
        return oi, self.user.first_name

    def _cumprimento_dia(self) -> str:
        return FRASES[date.today().toordinal() % len(FRASES)]

    def _pick(self, lista: list[str]) -> str:
        return lista[datetime.now().second % len(lista)].format(n=self.user.first_name)

    def _day_label(self, d: date) -> str:
        t = date.today()
        if d == t: return "Hoje"
        if d == t - timedelta(days=1): return "Ontem"
        if d == t + timedelta(days=1): return "Amanhã"
        return f"{WEEKDAYS_PT[d.weekday()].capitalize()}, {d.day} de {cal.MONTHS_PT[d.month]}"

    # ======================================================== dose row
    def _dose_row(self, med: Medication, sched: datetime, conf: DoseConfirmation | None, after) -> ft.Control:
        status = conf.status if conf else "pending"
        now = datetime.now()
        future = sched > now + timedelta(hours=12)

        if status == "confirmed":
            sub, subc = f"tomou às {conf.confirmed_at:%H:%M}", T.VERDE
            botao = ft.Container(ft.Icon(ft.Icons.CHECK_ROUNDED, color=T.BRANCO, size=24), width=44, height=44, bgcolor=T.VERDE, border_radius=22, border=border(), alignment=ft.Alignment(0, 0))
            acao = lambda e: (self.db.undo_confirmation(med.id, sched), after())
        elif status == "skipped":
            sub, subc = "não tomou", T.VERMELHO
            botao = ft.Container(ft.Icon(ft.Icons.CLOSE_ROUNDED, color=T.BRANCO, size=24), width=44, height=44, bgcolor=T.VERMELHO, border_radius=22, border=border(), alignment=ft.Alignment(0, 0))
            acao = lambda e: (self.db.undo_confirmation(med.id, sched), after())
        else:
            atrasado = sched < now - timedelta(minutes=30)
            sub, subc = ("passou do horário" if atrasado else "ainda não tomou"), (T.VERMELHO if atrasado else T.CINZA)
            botao = ft.Container(width=44, height=44, bgcolor=T.BRANCO, border_radius=22, border=border(), alignment=ft.Alignment(0, 0))
            acao = None if future else (lambda e: self._responder(med, sched, True, after))

        botao.on_click = acao

        botao_adiar = ft.Container()
        if status == "pending" and not future:
            botao_adiar = ft.IconButton(
                ft.Icons.SNOOZE_ROUNDED, icon_color=T.AMARELO, icon_size=24,
                tooltip="Adiar 5 min", on_click=lambda e: self._adiar(med, sched, after)
            )

        return card(
            ft.Row([
                med_icon(med, 52),
                ft.Column([txt(med.name, 16, bold=True, max_lines=1), txt(f"{sched:%H:%M}" + (f" · {med.dosage}" if med.dosage else ""), 12, T.CINZA), txt(sub, 11, subc, bold=True)], spacing=1, expand=True),
                botao_adiar,
                botao
            ], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
            padding=12, radius=22
        )

    def _responder(self, med: Medication, sched: datetime, tomou: bool, after) -> None:
        if tomou:
            self.db.confirm_dose(med.id, sched)
            snack(self.page, self._pick(ACERTOS), T.VERDE)
        else:
            self.db.skip_dose(med.id, sched)
            snack(self.page, self._pick(NAO_TOMOU), T.VERMELHO)
        after()

    def _adiar(self, med: Medication, sched: datetime, after) -> None:
        snack(self.page, "Lembrete adiado por 5 minutos!", T.AMARELO)
        self.page.run_task(self._agendar_adiamento, med, 5, sched)
        after()

    # ======================================================== INÍCIO
    def _show_home(self) -> None:
        today = date.today()
        meds = self.db.list_medications(self.user.id)
        confs = self.db.list_confirmations_between(self.user.id, datetime.combine(today, datetime.min.time()), datetime.combine(today, datetime.max.time()))
        by_key = {(c.medication_id, c.scheduled_at): c for c in confs}

        doses = doses_for_date(meds, today)
        resumo = day_summary(meds, confs, today)
        pendentes = [(m, s) for m, s in doses if not by_key.get((m.id, s)) or by_key[(m.id, s)].status == "pending"]

        oi, nome = self._saudacao()

        topo = ft.Column([
            txt(f"{oi},", 18, T.INK, bold=True),
            txt(f"{nome}!", 40, T.VERDE, titulo=True),
        ], spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

        progresso = card(
            ft.Column([
                ft.Row([ft.Icon(ft.Icons.CALENDAR_TODAY, color=T.VERDE),
                        txt(f"Hoje, {today.day} de {MONTHS_ABBR_PT[today.month]}", 14, T.INK, bold=True)], alignment=ft.MainAxisAlignment.CENTER),
                txt(f"{resumo['confirmed']} de {resumo['total']} remédios tomados", 12, T.CINZA, bold=True),
                ft.ProgressBar(value=resumo['progress'], color=T.VERDE, bgcolor=T.VERDE_CLARO, height=8)
            ], spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            bg=T.BRANCO, shadow=False, padding=16, radius=20
        )

        mac = mascot("feliz", 160) if not pendentes else mascot("pergunta", 160)

        if not doses:
            hero = big_button("Cadastrar meu primeiro remédio", lambda e: self._show_new_medication(), T.VERDE, T.BRANCO, ft.Icons.ADD_ROUNDED)
        elif not pendentes:
            hero = card(ft.Column([
                txt("Tudo tomado por hoje!", 22, T.VERDE, titulo=True),
                txt("Você é incrível.", 14, T.INK)
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER), bg=T.AMARELO, shadow=False, padding=20, radius=24)
        else:
            med, sched = pendentes[0]
            hero = card(ft.Column([
                txt("Tomô?", 40, T.VERDE, titulo=True),
                txt(f"{med.name} {med.dosage or ''}", 16, T.INK, bold=True),
                txt(f"às {sched:%H:%M}", 14, T.CINZA, bold=True),
                ft.Container(height=10),
                ft.Row([
                    ft.Container(
                        content=ft.Row([ft.Icon(ft.Icons.CHECK, color=T.BRANCO), txt("Tomei!", 15, T.BRANCO, bold=True)]),
                        bgcolor=T.VERDE, border_radius=24, padding=pad(16, 12, 16, 12), expand=True, alignment=ft.Alignment(0, 0),
                        on_click=lambda e, m=med, s=sched: self._responder(m, s, True, self._show_home)
                    ),
                    ft.Container(
                        content=ft.Row([ft.Icon(ft.Icons.CLOSE, color=T.BRANCO), txt("Não", 15, T.BRANCO, bold=True)]),
                        bgcolor=T.VERMELHO, border_radius=24, padding=pad(16, 12, 16, 12), expand=True, alignment=ft.Alignment(0, 0),
                        on_click=lambda e, m=med, s=sched: self._responder(m, s, False, self._show_home)
                    )
                ], spacing=10)
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4), bg=T.AMARELO, shadow=False, padding=24, radius=28)

        self._put([topo, ft.Container(height=10), progresso, ft.Container(height=20), mac, ft.Container(height=10), hero, ft.Container(height=20)], spacing=0)

    # ======================================================== HISTÓRICO
    def _show_history(self) -> None:
        borda = ft.OutlineInputBorder(border_radius=22, side=ft.BorderSide(2.5, T.INK))
        borda_focus = ft.OutlineInputBorder(border_radius=22, side=ft.BorderSide(2.5, T.VERDE))

        self.busca_field = ft.TextField(
            hint_text="Qual remédio você procura?", value=self._hist_query,
            prefix_icon=ft.Icons.SEARCH, border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus},
            bgcolor=T.BRANCO, on_change=self._on_search_change,
        )

        self.suggestions_box = ft.Column(spacing=4, visible=False)
        self._put([txt("Histórico", 34, titulo=True), txt("Veja seu histórico de doses", 14, T.CINZA), self.busca_field, self.suggestions_box, self._hist_body, ft.Container(height=8)])
        self._render_hist()

    def _on_search_change(self, e) -> None:
        self._hist_query = (e.control.value or "").strip()
        if self._hist_query:
            meds = self.db.list_medications(self.user.id, only_active=False)
            filtered = [m for m in meds if self._hist_query.lower() in m.name.lower()]
            if filtered:
                self.suggestions_box.controls = [
                    ft.Container(
                        content=ft.Row([ft.Icon(ft.Icons.MEDICATION, size=16, color=T.VERDE), txt(m.name, 14, bold=True)]),
                        bgcolor=T.BRANCO, border=border(1, T.CINZA),
                        border_radius=12, padding=10,
                        on_click=lambda e, name=m.name: self._select_suggestion(name)
                    ) for m in filtered
                ]
                self.suggestions_box.visible = True
            else:
                self.suggestions_box.visible = False
        else:
            self.suggestions_box.visible = False
        self._render_hist()
        self._update()

    def _select_suggestion(self, name: str) -> None:
        self._hist_query = name
        if self.busca_field: self.busca_field.value = name
        self.suggestions_box.visible = False
        self._render_hist()
        self._update()

    def _hist_set_mode(self, mode: str) -> None:
        self._hist_mode = mode; self._render_hist()

    def _hist_pick(self, d: date) -> None:
        self._hist_sel = d; self._render_hist()

    def _hist_step(self, direction: int) -> None:
        d = self._hist_sel
        if self._hist_mode == "day": d += timedelta(days=direction)
        elif self._hist_mode == "week": d += timedelta(days=7 * direction)
        else:
            y, m = d.year, d.month + direction
            y, m = (y + 1, 1) if m == 13 else (y - 1, 12) if m == 0 else (y, m)
            last = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
            d = date(y, m, min(d.day, last))
        self._hist_sel = d; self._render_hist()

    def _render_hist(self) -> None:
        today, sel, mode = date.today(), self._hist_sel, self._hist_mode
        meds = self.db.list_medications(self.user.id, only_active=False)
        meds_vis = [m for m in meds if self._hist_query.lower() in m.name.lower()] if self._hist_query else meds

        if mode == "month":
            first = sel.replace(day=1); ini = cal.week_start(first); fim = cal.week_start(first + timedelta(days=32)) + timedelta(days=6)
        else:
            ini = cal.week_start(sel); fim = ini + timedelta(days=6)

        confs = self.db.list_confirmations_between(self.user.id, datetime.combine(ini, datetime.min.time()), datetime.combine(fim, datetime.max.time()))
        dias = [ini + timedelta(days=i) for i in range((fim - ini).days + 1)]
        status = day_statuses(meds_vis, confs, dias, since=self.user.created_at.date())

        if mode == "day": titulo = self._day_label(sel)
        elif mode == "week":
            f = cal.week_start(sel); titulo = f"{f.day} {MONTHS_ABBR_PT[f.month]} – {(f + timedelta(days=6)).day} {MONTHS_ABBR_PT[(f + timedelta(days=6)).month]}"
        else: titulo = f"{cal.MONTHS_PT[sel.month].capitalize()} {sel.year}"

        nav = ft.Row([round_btn(ft.Icons.CHEVRON_LEFT_ROUNDED, lambda e: self._hist_step(-1)), txt(titulo, 18, titulo=True), round_btn(ft.Icons.CHEVRON_RIGHT_ROUNDED, lambda e: self._hist_step(1))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER)

        partes: list[ft.Control] = [toggle([("day", "Dia"), ("week", "Semana"), ("month", "Mês")], mode, self._hist_set_mode, {"day": T.AMARELO, "week": T.VERDE_CLARO, "month": T.VERDE}), nav]
        if mode == "week": partes.append(cal.week_strip(cal.week_start(sel), status, sel, today, self._hist_pick))
        elif mode == "month": partes += [cal.month_paper(sel.year, sel.month, status, sel, today, self._hist_pick), cal.legend()]

        doses = doses_for_date(meds_vis, sel)
        by_key = {(c.medication_id, c.scheduled_at): c for c in confs}
        cabeca = ft.Row([txt(self._day_label(sel) if mode != "day" else "Doses do dia", 18, titulo=True)] + ([chip(f"{sum(1 for m, s in doses if (m.id, s) in by_key and by_key[(m.id, s)].status == 'confirmed')}/{len(doses)}", T.AMARELO)] if doses else []), alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        partes.append(cabeca)
        if doses:
            for m, s in doses: partes.append(self._dose_row(m, s, by_key.get((m.id, s)), self._render_hist))
        else:
            partes.append(card(ft.Row([mascot("dorme", 90), txt("Sem remédio nesse dia.", 14, T.CINZA, bold=True)], alignment=ft.MainAxisAlignment.CENTER), shadow=False))
        self._hist_body.controls = partes
        self._update()

    # ======================================================== MEUS REMÉDIOS
    def _show_medications(self) -> None:
        if not self.user: return
        self._tab = 1
        self._render_nav()

        meds = self.db.list_medications(self.user.id, only_active=False)
        screen = MyMedicationsScreen(
            meds=meds,
            filtro_ativo=self._filtro_meds,
            on_new=self._show_new_medication,
            on_edit=self._show_edit_medication,
            on_delete=self._confirm_delete_med,
            on_toggle=self._toggle_medication,
            on_filter=self._set_filtro_meds
        )
        self._put([screen.build()], spacing=12)

    def _set_filtro_meds(self, ativo: bool) -> None:
        self._filtro_meds = ativo
        self._show_medications()

    def _toggle_medication(self, med: Medication) -> None:
        med.active = not med.active
        self.db.update_medication(med)
        snack(self.page, f"{med.name} {'retomado' if med.active else 'pausado'}!", T.VERDE if med.active else T.VERMELHO)
        async def _sincronizar():
            await self._cancelar_notificacoes_medicamento(med)
            await self._agendar_medicamento(med)  # ignora se estiver pausado
        self.page.run_task(_sincronizar)
        self._show_medications()

    def _show_new_medication(self) -> None:
        if not self.user: return
        screen = NewMedicationScreen(page=self.page, user_id=self.user.id, on_save=self._save_medication, on_cancel=self._show_medications)
        self._put([screen.build()], spacing=12)

    def _show_edit_medication(self, med: Medication) -> None:
        if not self.user: return
        screen = NewMedicationScreen(
            page=self.page, user_id=self.user.id, on_save=self._save_medication,
            on_cancel=self._show_medications, medication=med,
            on_delete=self._confirm_delete_med)
        self._put([screen.build()], spacing=12)

    def _save_medication(self, med: Medication) -> None:
        is_edit = med.id > 0
        if is_edit:
            self.db.update_medication(med)
            snack(self.page, f"{med.name} atualizado!", T.VERDE)
        else:
            self.db.create_medication(med)
            snack(self.page, f"{med.name} cadastrado!", T.VERDE)
        async def _agenda():
            if is_edit: await self._cancelar_notificacoes_medicamento(med)
            await self._agendar_medicamento(med)
        self.page.run_task(_agenda)
        self._show_medications()

    def _confirm_delete_med(self, med: Medication) -> None:
        dialog = ft.AlertDialog(
            title=txt("Remover remédio?", 18, titulo=True),
            content=txt(f"Quer remover {med.name}?\nO histórico dele também vai.", 14, T.INK),
            actions=[ft.TextButton("Cancelar", on_click=lambda e: self._close_dialog()), ft.TextButton("Remover", on_click=lambda e, m=med: self._delete_med(m))]
        )
        self._open_dialog(dialog)

    def _delete_med(self, med: Medication) -> None:
        async def _do():
            await self._cancelar_notificacoes_medicamento(med)
            self.db.delete_medication(med.id)
            self._close_dialog()
            snack(self.page, f"{med.name} removido.", T.VERMELHO)
            self._show_medications()
        self.page.run_task(_do)

    def _open_dialog(self, dialog: ft.AlertDialog) -> None:
        if hasattr(self.page, "show_dialog"): self.page.show_dialog(dialog)
        else:
            self.page.dialog = dialog; dialog.open = True; self.page.update()

    def _close_dialog(self) -> None:
        if hasattr(self.page, "pop_dialog"): self.page.pop_dialog()
        else:
            self.page.dialog.open = False; self.page.update()

    # ======================================================== PERFIL
    def _show_profile(self) -> None:
        u = self.user
        borda = ft.OutlineInputBorder(border_radius=18, side=ft.BorderSide(2.5, T.INK))
        borda_focus = ft.OutlineInputBorder(border_radius=18, side=ft.BorderSide(2.5, T.VERDE))
        nome = ft.TextField(label="Seu nome", value=u.name, border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus}, bgcolor=T.BRANCO, on_change=self._on_name_change)
        escolhas = ft.Row([avatar(p, 50, selected=(u.avatar_path == p or (not u.avatar_path and p == AVATARS[0])), on_click=lambda e, path=p: self._on_avatar(path)) for p in AVATARS], wrap=True, spacing=4, run_spacing=4, alignment=ft.MainAxisAlignment.CENTER)
        slider = ft.Slider(min=0.85, max=1.3, divisions=9, value=T.scale(), label="{value}×", active_color=T.VERDE, thumb_color=T.INK)
        slider.on_change_end = self._on_font_end
        topo = card(ft.Column([avatar(u.avatar_path, 110), txt(u.name or "Sem nome", 30, titulo=True), txt("Seus dados ficam só no seu celular.", 12, T.INK, leve=True)], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2), bg=T.VERDE_CLARO, radius=28)
        self._put([topo, section_title("ESCOLHE SUA CARINHA"), card(escolhas, padding=10), section_title("COMO A GENTE TE CHAMA?"), nome, section_title("PREFERÊNCIAS"), card(ft.Column([ft.Row([txt("Avisar na hora do remédio", 14, bold=True, expand=True), ft.Switch(value=u.notifications_enabled, on_change=self._on_notif_change, active_color=T.VERDE)]), txt("Tamanho das letras", 14, bold=True), slider], spacing=4)), card(ft.Row([mascot("feliz", 90), ft.Column([txt("Tomô? v0.4", 20, titulo=True), txt("Copyright © 2026 Tomô?", 12, T.INK, leve=True)], spacing=2, expand=True)], vertical_alignment=ft.CrossAxisAlignment.CENTER), bg=T.AMARELO, radius=24), ft.Container(height=8)])

    def _on_name_change(self, e) -> None:
        novo = (e.control.value or "").strip()
        if novo and novo != self.user.name:
            self.user.name = novo; self.db.update_user(self.user)

    def _on_avatar(self, path: str) -> None:
        self.user.avatar_path = path; self.db.update_user(self.user); self._show_profile()

    def _on_notif_change(self, e) -> None:
        self.user.notifications_enabled = bool(e.control.value); self.db.update_user(self.user)
        async def _do():
            if self.user.notifications_enabled: await self._iniciar_notificacoes()
            else: await self._cancelar_todas_notificacoes()
        self.page.run_task(_do)

    def _on_font_end(self, e) -> None:
        self.user.font_scale = float(e.control.value); T.set_scale(self.user.font_scale); self.db.update_user(self.user); self._show_profile()