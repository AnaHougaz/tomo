"""Tomô? — app de lembrete de remédio, exames e consultas de rotina."""
from __future__ import annotations

import base64
import inspect
import shutil
from datetime import date, datetime, time, timedelta
from pathlib import Path

import flet as ft
import flet_notifications as ftn

from tomo import theme as T
from tomo.components import calendario as cal
from tomo.components.recompensas import (
    barra_duolingo,
    contar_trofeus,
    grade_trofeus,
    mostrar_tela_recompensa,
)
from tomo.components.tour import Tour, tour_visto
from tomo.components.ui import (
    AVATARS,
    avatar,
    big_button,
    border,
    card,
    chip,
    hard_shadow,
    mascot,
    med_icon,
    pad,
    round_btn,
    routine_icon,
    section_title,
    snack,
    toggle,
    txt,
)
from tomo.models.medication import DoseConfirmation, Medication
from tomo.models.routine import RoutineExam
from tomo.models.user import User
from tomo.screens import MyMedicationsScreen, NewMedicationScreen, OnboardingScreen
from tomo.services.database import Database, resolve_db_path
from tomo.services.notification_actions import (
    ACTION_SNOOZE_5,
    ACTION_SNOOZE_10,
    ACTION_TAKEN,
    build_payload,
    parse_payload,
    snooze_minutes,
    snooze_notification_id,
)
from tomo.services.schedule import day_statuses, day_summary, doses_for_date, routines_for_date

_FIT = getattr(ft, "BoxFit", None) or getattr(ft, "ImageFit")

WEEKDAYS_PT = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MONTHS_ABBR_PT = ["", "jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

NAO_TOMOU = ["Tudo bem, {n}. Anotei aqui.", "Sem stress! Anotado."]

NOTIF_TITLE = "Tomô? ⏰"
CANAL_ALARME = "tomo_alarme_v1"
MASCOTE = Path(__file__).parent / "assets" / "images" / "mascote.png"
ROUTINE_NOTIF_OFFSET = 900_000


class TomoApp:
    def __init__(self, db: Database | None = None) -> None:
        self.db = db or Database()
        self.page: ft.Page | None = None
        self.user: User | None = None
        self.notifications: ftn.Notifications | None = None
        self._tab = 0
        self._filtro_meds = True
        self._secao_cuidados = "remedios"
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
        self.notifications = ftn.Notifications(
            on_action=self._on_notification_action,
            on_tap=self._on_notification_tap,
        )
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

        self.content = ft.Container(expand=True, padding=pad(18, 16, 18, 0))
        self.nav = ft.Container(padding=pad(14, 6, 14, 10))

        if self.user:
            self._tab_change(0)
        else:
            self._show_onboarding()

        shell = ft.SafeArea(
            content=ft.Column([self.content, self.nav], expand=True, spacing=0),
            expand=True,
        )

        fundo = ft.Container(
            expand=True,
            image=ft.DecorationImage(src="/images/wallpaper.jpg", fit=_FIT.COVER),
            content=ft.Stack(
                controls=[
                    ft.Container(
                        content=ft.Image(src="/images/onda.svg", width=400, fit=_FIT.CONTAIN),
                        bottom=-20,
                        left=0,
                        right=0,
                        alignment=ft.Alignment(0, 1),
                    ),
                    ft.Container(
                        content=shell,
                        padding=pad(0, 20, 0, 28),
                        left=0,
                        top=0,
                        right=0,
                        bottom=0,
                    ),
                ],
                expand=True,
            ),
        )

        page.add(fundo)

        if self.user:
            page.run_task(self._iniciar_notificacoes)

    # ======================================================== gamificação (anti-spam)
    def _ganhar_recompensa(
        self,
        claim_key: str,
        titulo: str,
        xp: int = 15,
        gemas: int = 5,
        icone: str = ft.Icons.EMOJI_EVENTS_ROUNDED,
        cor: str = T.AMARELO,
        subtitulo: str | None = None,
        contar_ofensiva: bool = True,
    ) -> bool:
        if not self.user:
            return False
        if not self.db.claim_reward_once(claim_key):
            return False

        hoje = date.today()
        if contar_ofensiva:
            if self.user.last_active_date == hoje - timedelta(days=1):
                self.user.streak_days += 1
            elif self.user.last_active_date != hoje:
                self.user.streak_days = max(1, self.user.streak_days)
            self.user.last_active_date = hoje

        nivel_antes = self.user.level
        self.user.xp += xp
        self.user.gems += gemas
        self.db.update_user(self.user)

        if self.user.level > nivel_antes:
            titulo = f"Subiu para {self.user.level_title}!"
            icone = ft.Icons.WORKSPACE_PREMIUM_ROUNDED
            cor = T.ROXO

        mostrar_tela_recompensa(
            self.page,
            titulo_recompensa=titulo,
            xp_ganho=xp,
            gemas_ganhas=gemas,
            icone=icone,
            cor_icone=cor,
            subtitulo=subtitulo,
        )
        return True

    def _abrir_bau_diario(self, e=None) -> None:
        if not self.user:
            return
        hoje = date.today()
        if self.user.daily_chest_claimed_date == hoje:
            return
        self.user.daily_chest_claimed_date = hoje
        self.db.update_user(self.user)
        self._ganhar_recompensa(
            claim_key=f"chest:{hoje.isoformat()}",
            titulo="Baú Diário Aberto!",
            xp=25,
            gemas=20,
            icone=ft.Icons.CARD_GIFTCARD_ROUNDED,
            cor=T.AMARELO,
            subtitulo="Volte amanhã para mais prêmios!",
            contar_ofensiva=False,
        )
        self._show_home()

    # ======================================================== notificações
    def _android(self) -> bool:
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
            for rotina in self.db.list_routines(self.user.id, only_active=True):
                await self._agendar_rotina(rotina)
        except Exception as e:
            print(f"[notificações] erro ao iniciar: {e!r}")

    async def _modo_agendamento(self):
        if not self._android():
            return ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE
        if await self.notifications.can_schedule_exact_alarms():
            return ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE
        return ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE

    async def _criar_canal(self) -> None:
        if not self._android():
            return
        await self.notifications.create_channel(
            ftn.NotificationChannel(
                id=CANAL_ALARME,
                name="Alarme de remédio",
                importance=ftn.AndroidImportance.MAX,
                sound="tomo_alarme",
                audio_attributes_usage=ftn.AndroidAudioAttributesUsage.ALARM,
                vibration_pattern=[0, 800, 500, 800],
            )
        )

    def _acoes_notificacao(self):
        return [
            ftn.NotificationAction(id=ACTION_SNOOZE_5, title="Adiar 5 min", foreground=True, cancel_notification=True),
            ftn.NotificationAction(id=ACTION_SNOOZE_10, title="Adiar 10 min", foreground=True, cancel_notification=True),
            ftn.NotificationAction(id=ACTION_TAKEN, title="Tomei", foreground=True, cancel_notification=True),
        ]

    def _opcoes_notificacao(self):
        mascote = ftn.AndroidBytesBitmap(data=MASCOTE.read_bytes()) if MASCOTE.exists() else None
        return ftn.NotificationOptions(
            android=ftn.AndroidOptions(
                channel=CANAL_ALARME,
                category=ftn.AndroidCategory.ALARM,
                visibility=ftn.AndroidVisibility.PUBLIC,
                full_screen_intent=True,
                additional_flags=ftn.AndroidFlag.INSISTENT,
                large_icon=mascote,
            ),
            ios=ftn.DarwinOptions(
                interruption_level=ftn.DarwinInterruptionLevel.ACTIVE,
                present_banner=True,
                present_list=True,
                present_sound=True,
            ),
        )

    async def _agendar_medicamento(self, med: Medication) -> None:
        if self.page.web or not self.user.notifications_enabled or not med.active:
            return
        try:
            now = datetime.now()
            doses = [d for i in range(15) for d in doses_for_date([med], now.date() + timedelta(days=i))]
            futuras = [quando for _, quando in doses if quando > now][:10]
            modo = await self._modo_agendamento()
            for idx, quando in enumerate(futuras):
                await self.notifications.schedule(
                    id=med.id * 1000 + idx,
                    when=quando,
                    title=NOTIF_TITLE,
                    body=f"Tá na hora do seu {med.name}" + (f" ({med.dosage})" if med.dosage else "") + ".",
                    payload=build_payload(med.id, quando),
                    schedule_mode=modo,
                    actions=self._acoes_notificacao(),
                    options=self._opcoes_notificacao(),
                )
        except Exception as e:
            print(f"[notificações] erro {med.name}: {e!r}")

    async def _agendar_rotina(self, item: RoutineExam) -> None:
        if self.page.web or not self.user.notifications_enabled or not item.active:
            return
        try:
            h, m = map(int, item.time_str.split(":"))
            quando = datetime.combine(item.next_date, time(h, m))
            if quando <= datetime.now():
                return
            modo = await self._modo_agendamento()
            tipo = "exame" if item.kind == "exame" else "consulta"
            await self.notifications.schedule(
                id=ROUTINE_NOTIF_OFFSET + item.id,
                when=quando,
                title=f"Lembrete de {tipo} 🩺",
                body=f"Hoje tem {item.title}" + (f" ({item.location})" if item.location else "") + "!",
                schedule_mode=modo,
                options=self._opcoes_notificacao(),
            )
        except Exception as e:
            print(f"[notificações] erro rotina {item.title}: {e!r}")

    async def _cancelar_rotina(self, item_id: int) -> None:
        if self.page.web:
            return
        try:
            await self.notifications.cancel(ROUTINE_NOTIF_OFFSET + item_id)
        except Exception:
            pass

    async def _cancelar_todas_notificacoes(self) -> None:
        try:
            await self.notifications.cancel_all()
        except Exception:
            pass

    async def _cancelar_notificacoes_medicamento(self, med: Medication) -> None:
        if self.page.web:
            return
        ids = [med.id * 1000 + idx for idx in range(10)]
        ids.append(snooze_notification_id(med.id))
        for notif_id in ids:
            try:
                await self.notifications.cancel(notif_id)
            except Exception:
                pass

    def _med_por_id(self, med_id: int | None) -> Medication | None:
        if med_id is None or not self.user:
            return None
        for med in self.db.list_medications(self.user.id, only_active=False):
            if med.id == med_id:
                return med
        return None

    async def _agendar_adiamento(
        self,
        med: Medication,
        minutos: int,
        scheduled_at: datetime | None = None,
        snooze_count: int = 0,
    ) -> None:
        if self.page.web:
            return
        try:
            await self.notifications.schedule(
                id=snooze_notification_id(med.id),
                when=timedelta(minutes=minutos),
                title=NOTIF_TITLE,
                body=f"Tá na hora do seu {med.name} (adiado)",
                payload=build_payload(med.id, scheduled_at or datetime.now(), snooze_count + 1),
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
        try:
            info = parse_payload(e.payload)
            med = self._med_por_id(info["med_id"])
            if med is None:
                return
            scheduled_at = info["scheduled_at"] or datetime.now()
            minutos = snooze_minutes(e.action_id)
            if minutos is not None:
                if e.id is not None:
                    try:
                        await self.notifications.cancel(e.id)
                    except Exception:
                        pass
                await self._agendar_adiamento(med, minutos, scheduled_at, info["snooze_count"])
                snack(self.page, f"Lembrete adiado por {minutos} minutos!", T.AMARELO)
            elif e.action_id == ACTION_TAKEN:
                self.db.confirm_dose(med.id, scheduled_at)
                for notif_id in (e.id, snooze_notification_id(med.id)):
                    if notif_id is not None:
                        try:
                            await self.notifications.cancel(notif_id)
                        except Exception:
                            pass
                ganhou = self._ganhar_recompensa(
                    claim_key=f"med:{med.id}:{scheduled_at.isoformat()}",
                    titulo=f"{med.name} tomado!",
                    xp=15,
                    gemas=5,
                    icone=ft.Icons.CHECK_CIRCLE_ROUNDED,
                    cor=T.VERDE,
                )
                if not ganhou:
                    snack(self.page, f"{med.name} confirmado!", T.VERDE)
            else:
                return
            if self.user:
                self._tab_change(0)
        except Exception as ex:
            print(f"[notificações] erro na ação {getattr(e, 'action_id', '?')}: {ex!r}")

    # ======================================================== navegação (5 abas)
    def _tab_change(self, i: int) -> None:
        if not self.user:
            return
        if i == 2:
            self._show_new_item()
            return

        self._tab = i
        self._render_nav()

        if i == 0:
            self._show_home()
        elif i == 1:
            self._show_medications()
        elif i == 3:
            self._show_history()
        elif i == 4:
            self._show_profile()

    def _render_nav(self) -> None:
        itens = [
            (ft.Icons.HOME_ROUNDED, "Início"),
            (ft.Icons.MEDICATION_ROUNDED, "Meus Cuidados"),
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

            botoes.append(
                ft.Container(
                    content=ft.Icon(icon, color=cor_fg, size=28),
                    bgcolor=cor_bg,
                    border_radius=16,
                    padding=pad(12, 12, 12, 12),
                    alignment=ft.Alignment(0, 0),
                    tooltip=label,
                    on_click=lambda e, k=i: self._tab_change(k),
                    expand=True,
                )
            )
        self.nav.content = ft.Container(
            content=ft.Row(botoes, alignment=ft.MainAxisAlignment.SPACE_AROUND),
            bgcolor=T.BRANCO,
            border_radius=30,
            padding=4,
            shadow=hard_shadow(2, T.alpha(T.INK, 0.1)),
            border=border(2, T.VERDE_CLARO),
        )

    def _put(self, controls: list[ft.Control], spacing: float = 14) -> None:
        self.content.content = ft.Column(
            controls,
            scroll=ft.ScrollMode.AUTO,
            spacing=spacing,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._update()

    def _update(self) -> None:
        if self.page:
            self.page.update()

    # ======================================================== onboarding (Tour só aqui)
    def _show_onboarding(self) -> None:
        self.nav.content = None
        self._put([OnboardingScreen(self._finish_onboarding, existing_user=self.user).build()], spacing=14)

    def _finish_onboarding(self, user: User) -> None:
        if self.user and self.user.id:
            self.user.name = user.name
            if user.avatar_path:
                self.user.avatar_path = user.avatar_path
            self.user.track_meds = True
            self.user.track_exams = True
            self.user.track_water = False
            self.user.track_exercise = False
            self.db.update_user(self.user)
        else:
            self.user = self.db.create_user(user)
        T.set_scale(self.user.font_scale)
        self._tab_change(0)
        self.page.run_task(self._iniciar_notificacoes)
        Tour(self.page).start()

    # ======================================================== util
    def _saudacao(self) -> tuple[str, str]:
        h = datetime.now().hour
        oi = "Bom dia" if 5 <= h < 12 else "Boa tarde" if 12 <= h < 18 else "Boa noite"
        return oi, self.user.first_name

    def _pick(self, lista: list[str]) -> str:
        return lista[datetime.now().second % len(lista)].format(n=self.user.first_name)

    def _day_label(self, d: date) -> str:
        t = date.today()
        if d == t:
            return "Hoje"
        if d == t - timedelta(days=1):
            return "Ontem"
        if d == t + timedelta(days=1):
            return "Amanhã"
        return f"{WEEKDAYS_PT[d.weekday()].capitalize()}, {d.day} de {cal.MONTHS_PT[d.month]}"

    # ======================================================== dose & rotina rows
    def _dose_row(self, med: Medication, sched: datetime, conf: DoseConfirmation | None, after) -> ft.Control:
        status = conf.status if conf else "pending"
        now = datetime.now()
        future = sched > now + timedelta(hours=12)

        if status == "confirmed":
            sub, subc = f"tomou às {conf.confirmed_at:%H:%M}", T.VERDE
            botao = ft.Container(
                ft.Icon(ft.Icons.CHECK_ROUNDED, color=T.BRANCO, size=24),
                width=44,
                height=44,
                bgcolor=T.VERDE,
                border_radius=22,
                border=border(),
                alignment=ft.Alignment(0, 0),
            )
            acao = lambda e: (self.db.undo_confirmation(med.id, sched), after())
        elif status == "skipped":
            sub, subc = "não tomou", T.VERMELHO
            botao = ft.Container(
                ft.Icon(ft.Icons.CLOSE_ROUNDED, color=T.BRANCO, size=24),
                width=44,
                height=44,
                bgcolor=T.VERMELHO,
                border_radius=22,
                border=border(),
                alignment=ft.Alignment(0, 0),
            )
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
                ft.Icons.SNOOZE_ROUNDED,
                icon_color=T.AMARELO,
                icon_size=24,
                tooltip="Adiar 5 min",
                on_click=lambda e: self._adiar(med, sched, after),
            )

        return card(
            ft.Row(
                [
                    med_icon(med, 52),
                    ft.Column(
                        [
                            txt(med.name, 16, bold=True, max_lines=1),
                            txt(f"{sched:%H:%M}" + (f" · {med.dosage}" if med.dosage else ""), 12, T.CINZA),
                            txt(sub, 11, subc, bold=True),
                        ],
                        spacing=1,
                        expand=True,
                    ),
                    botao_adiar,
                    botao,
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            padding=12,
            radius=22,
        )

    def _routine_row(self, item: RoutineExam, done: bool, day: date, after) -> ft.Control:
        today = date.today()
        pode_concluir = (not done) and (day <= today) and (item.next_date <= today)
        tipo_label = "Exame" if item.kind == "exame" else "Consulta"

        if done:
            sub, subc = "concluído!", T.VERDE
            direita: ft.Control = ft.Container(
                ft.Icon(ft.Icons.CHECK_ROUNDED, color=T.BRANCO, size=24),
                width=44,
                height=44,
                bgcolor=T.VERDE,
                border_radius=22,
                border=border(),
                alignment=ft.Alignment(0, 0),
            )
        elif pode_concluir:
            sub = "atrasado" if day < today else "agendado para hoje"
            subc = T.VERMELHO if day < today else T.AZUL
            direita = ft.Container(
                content=txt("Fiz!", 13, T.BRANCO, bold=True),
                bgcolor=T.VERDE,
                border_radius=16,
                border=border(2),
                padding=pad(14, 10, 14, 10),
                on_click=lambda e, it=item: self._complete_routine(it, after),
            )
        else:
            sub, subc = f"agendado ({item.frequencia_texto})", T.AZUL
            direita = chip(item.time_str, T.CEU)

        return card(
            ft.Row(
                [
                    routine_icon(item, 52),
                    ft.Column(
                        [
                            txt(f"{tipo_label}: {item.title}", 15, bold=True, max_lines=1),
                            txt(f"{item.time_str}" + (f" · {item.location}" if item.location else ""), 12, T.CINZA),
                            txt(sub, 11, subc, bold=True),
                        ],
                        spacing=1,
                        expand=True,
                    ),
                    direita,
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            padding=12,
            radius=22,
        )

    def _responder(self, med: Medication, sched: datetime, tomou: bool, after) -> None:
        if tomou:
            self.db.confirm_dose(med.id, sched)
            today = date.today()
            meds = self.db.list_medications(self.user.id)
            confs = self.db.list_confirmations_between(
                self.user.id,
                datetime.combine(today, datetime.min.time()),
                datetime.combine(today, datetime.max.time()),
            )
            resumo = day_summary(meds, confs, today)
            fechou_dia = resumo["total"] > 0 and resumo["confirmed"] == resumo["total"]

            dose_key = f"med:{med.id}:{sched.isoformat()}"
            if fechou_dia and self.db.claim_reward_once(f"day_full:{today.isoformat()}"):
                self.db.claim_reward_once(dose_key)
                self._ganhar_recompensa(
                    claim_key=f"day_full_modal:{today.isoformat()}",
                    titulo="Dia 100% Completo!",
                    xp=40,
                    gemas=15,
                    icone=ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED,
                    cor=T.LARANJA,
                    subtitulo="Todos os remédios de hoje tomados!",
                )
            else:
                ganhou = self._ganhar_recompensa(
                    claim_key=dose_key,
                    titulo=f"{med.name} tomado!",
                    xp=15,
                    gemas=5,
                    icone=ft.Icons.STAR_ROUNDED,
                    cor=T.VERDE,
                )
                if not ganhou:
                    snack(self.page, f"{med.name} confirmado!", T.VERDE)
        else:
            self.db.skip_dose(med.id, sched)
            snack(self.page, self._pick(NAO_TOMOU), T.VERMELHO)
        after()

    def _adiar(self, med: Medication, sched: datetime, after) -> None:
        snack(self.page, "Lembrete adiado por 5 minutos!", T.AMARELO)
        self.page.run_task(self._agendar_adiamento, med, 5, sched)
        after()

    def _complete_routine(self, item: RoutineExam, after=None) -> None:
        today = date.today()
        if item.next_date > today:
            snack(self.page, f"Agendado só para {item.next_date:%d/%m/%Y}!", T.AMARELO)
            return

        data_ocorrencia = item.next_date
        claim_key = f"routine:{item.id}:{data_ocorrencia.isoformat()}"

        self.db.record_routine_completion(item.id, today)
        item.completed_count += 1
        proxima = item.proxima_data(today)
        if proxima:
            item.next_date = proxima
            sub = f"Próximo agendado para {proxima:%d/%m/%Y}"
        else:
            item.active = False
            sub = "Rotina concluída!"

        self.db.update_routine(item)

        async def _reagendar():
            await self._cancelar_rotina(item.id)
            if item.active:
                await self._agendar_rotina(item)

        self.page.run_task(_reagendar)

        ganhou = self._ganhar_recompensa(
            claim_key=claim_key,
            titulo=f"{item.title} concluído!",
            xp=40,
            gemas=15,
            icone=ft.Icons.VERIFIED_ROUNDED,
            cor=T.VERDE,
            subtitulo=sub,
        )
        if not ganhou:
            snack(self.page, f"{item.title} concluído!", T.VERDE)

        if after:
            after()

    # ======================================================== INÍCIO
    def _show_home(self) -> None:
        today = date.today()
        meds = self.db.list_medications(self.user.id)
        confs = self.db.list_confirmations_between(
            self.user.id,
            datetime.combine(today, datetime.min.time()),
            datetime.combine(today, datetime.max.time()),
        )
        by_key = {(c.medication_id, c.scheduled_at): c for c in confs}

        doses = doses_for_date(meds, today)
        resumo_meds = day_summary(meds, confs, today)
        pendentes_med = [(m, s) for m, s in doses if not by_key.get((m.id, s)) or by_key[(m.id, s)].status == "pending"]

        rotinas = self.db.list_routines(self.user.id, only_active=False)
        rotinas_comp_hoje = self.db.list_routine_completions_between(self.user.id, today, today)
        rotinas_hoje = routines_for_date(rotinas, rotinas_comp_hoje, today)
        rotinas_atrasadas = [r for r in rotinas if r.active and r.next_date < today]

        pendentes_rotina = rotinas_atrasadas + [r for r, done in rotinas_hoje if not done]
        concluidas_rotina_hoje = sum(1 for _, done in rotinas_hoje if done)

        total_cuidados = resumo_meds["total"] + len(rotinas_hoje) + len(rotinas_atrasadas)
        feitos_cuidados = resumo_meds["confirmed"] + concluidas_rotina_hoje
        progresso_geral = (feitos_cuidados / total_cuidados) if total_cuidados > 0 else 0.0

        oi, nome = self._saudacao()
        bau_disponivel = self.user.daily_chest_claimed_date != today

        faixa_duo = barra_duolingo(
            self.user,
            on_chest_click=self._abrir_bau_diario,
            chest_ready=bau_disponivel,
        )

        topo = ft.Column(
            [
                txt(f"{oi},", 16, T.INK, bold=True),
                txt(f"{nome}!", 36, T.VERDE, titulo=True),
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )

        tem_rotina_hoje = (len(rotinas_hoje) + len(rotinas_atrasadas)) > 0
        texto_progresso = (
            f"{feitos_cuidados} de {total_cuidados} cuidados concluídos hoje"
            if tem_rotina_hoje
            else f"{resumo_meds['confirmed']} de {resumo_meds['total']} remédios tomados"
        )

        progresso = card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.CALENDAR_TODAY, color=T.VERDE),
                            txt(f"Hoje, {today.day} de {MONTHS_ABBR_PT[today.month]}", 14, T.INK, bold=True),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    txt(texto_progresso, 12, T.CINZA, bold=True),
                    ft.ProgressBar(value=progresso_geral, color=T.VERDE, bgcolor=T.VERDE_CLARO, height=10, border_radius=6),
                ],
                spacing=5,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bg=T.BRANCO,
            shadow=False,
            padding=14,
            radius=20,
        )

        mac = mascot("feliz", 140) if (not pendentes_med and not pendentes_rotina) else mascot("pergunta", 140)

        if total_cuidados == 0:
            hero = big_button(
                "Cadastrar remédio, exame ou consulta",
                lambda e: self._show_new_item(),
                T.VERDE,
                T.BRANCO,
                ft.Icons.ADD_ROUNDED,
            )
        elif not pendentes_med and not pendentes_rotina:
            hero = card(
                ft.Column(
                    [
                        txt("Tudo em dia por hoje!", 22, T.VERDE, titulo=True),
                        txt("Remédios e check-ups concluídos.", 14, T.INK),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                bg=T.AMARELO,
                shadow=False,
                padding=20,
                radius=24,
            )
        elif pendentes_med:
            med, sched = pendentes_med[0]
            hero = card(
                ft.Column(
                    [
                        txt("Tomô?", 38, T.VERDE, titulo=True),
                        txt(f"{med.name} {med.dosage or ''}", 16, T.INK, bold=True),
                        txt(f"às {sched:%H:%M}", 14, T.CINZA, bold=True),
                        ft.Container(height=8),
                        ft.Row(
                            [
                                ft.Container(
                                    content=ft.Row([ft.Icon(ft.Icons.CHECK, color=T.BRANCO), txt("Tomei!", 15, T.BRANCO, bold=True)]),
                                    bgcolor=T.VERDE,
                                    border_radius=24,
                                    padding=pad(16, 12, 16, 12),
                                    expand=True,
                                    alignment=ft.Alignment(0, 0),
                                    on_click=lambda e, m=med, s=sched: self._responder(m, s, True, self._show_home),
                                ),
                                ft.Container(
                                    content=ft.Row([ft.Icon(ft.Icons.CLOSE, color=T.BRANCO), txt("Não", 15, T.BRANCO, bold=True)]),
                                    bgcolor=T.VERMELHO,
                                    border_radius=24,
                                    padding=pad(16, 12, 16, 12),
                                    expand=True,
                                    alignment=ft.Alignment(0, 0),
                                    on_click=lambda e, m=med, s=sched: self._responder(m, s, False, self._show_home),
                                ),
                            ],
                            spacing=10,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4,
                ),
                bg=T.AMARELO,
                shadow=False,
                padding=22,
                radius=28,
            )
        else:
            rot = pendentes_rotina[0]
            tipo_rot = "Exame" if rot.kind == "exame" else "Consulta"
            atrasado = rot.next_date < today
            hero = card(
                ft.Column(
                    [
                        txt("Fez hoje?" if not atrasado else "Pendente!", 34, T.AZUL, titulo=True),
                        txt(f"{tipo_rot}: {rot.title}", 16, T.INK, bold=True),
                        txt(
                            f"{rot.next_date:%d/%m} às {rot.time_str}" + (f" · {rot.location}" if rot.location else ""),
                            13,
                            T.CINZA,
                            bold=True,
                        ),
                        ft.Container(height=8),
                        big_button(
                            "Fiz / Concluído!",
                            lambda e, it=rot: self._complete_routine(it, self._show_home),
                            T.VERDE,
                            T.BRANCO,
                            ft.Icons.CHECK_CIRCLE_ROUNDED,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4,
                ),
                bg=T.CEU,
                shadow=False,
                padding=22,
                radius=28,
            )

        itens_home: list[ft.Control] = [faixa_duo, topo, progresso, mac, hero]

        if pendentes_med and pendentes_rotina:
            itens_home.append(section_title("EXAMES E CONSULTAS DE HOJE"))
            for rot in pendentes_rotina:
                itens_home.append(self._routine_row(rot, False, rot.next_date, self._show_home))

        itens_home.append(ft.Container(height=12))
        self._put(itens_home, spacing=10)

    # ======================================================== HISTÓRICO / CALENDÁRIO
    def _show_history(self) -> None:
        borda = ft.OutlineInputBorder(border_radius=22, side=ft.BorderSide(2.5, T.INK))
        borda_focus = ft.OutlineInputBorder(border_radius=22, side=ft.BorderSide(2.5, T.VERDE))

        self.busca_field = ft.TextField(
            hint_text="Procurar remédio, exame ou consulta...",
            value=self._hist_query,
            prefix_icon=ft.Icons.SEARCH,
            border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus},
            bgcolor=T.BRANCO,
            on_change=self._on_search_change,
        )

        self.suggestions_box = ft.Column(spacing=4, visible=False)
        self._put(
            [
                txt("Histórico", 34, titulo=True),
                txt("Remédios, exames e consultas", 14, T.CINZA),
                self.busca_field,
                self.suggestions_box,
                self._hist_body,
                ft.Container(height=8),
            ]
        )
        self._render_hist()

    def _on_search_change(self, e) -> None:
        self._hist_query = (e.control.value or "").strip()
        if self._hist_query:
            q = self._hist_query.lower()
            meds = self.db.list_medications(self.user.id, only_active=False)
            rotinas = self.db.list_routines(self.user.id, only_active=False)
            sugestoes: list[ft.Control] = []

            for m in meds:
                if q in m.name.lower():
                    sugestoes.append(
                        ft.Container(
                            content=ft.Row([ft.Icon(ft.Icons.MEDICATION, size=16, color=T.VERDE), txt(m.name, 14, bold=True)]),
                            bgcolor=T.BRANCO,
                            border=border(1, T.CINZA),
                            border_radius=12,
                            padding=10,
                            on_click=lambda e, name=m.name: self._select_suggestion(name),
                        )
                    )
            for r in rotinas:
                if q in r.title.lower():
                    sugestoes.append(
                        ft.Container(
                            content=ft.Row([ft.Icon(ft.Icons.MEDICAL_SERVICES_ROUNDED, size=16, color=T.AZUL), txt(r.title, 14, bold=True)]),
                            bgcolor=T.BRANCO,
                            border=border(1, T.CINZA),
                            border_radius=12,
                            padding=10,
                            on_click=lambda e, name=r.title: self._select_suggestion(name),
                        )
                    )
            self.suggestions_box.controls = sugestoes
            self.suggestions_box.visible = bool(sugestoes)
        else:
            self.suggestions_box.visible = False
        self._render_hist()
        self._update()

    def _select_suggestion(self, name: str) -> None:
        self._hist_query = name
        if self.busca_field:
            self.busca_field.value = name
        self.suggestions_box.visible = False
        self._render_hist()
        self._update()

    def _hist_set_mode(self, mode: str) -> None:
        self._hist_mode = mode
        self._render_hist()

    def _hist_pick(self, d: date) -> None:
        self._hist_sel = d
        self._render_hist()

    def _hist_step(self, direction: int) -> None:
        d = self._hist_sel
        if self._hist_mode == "day":
            d += timedelta(days=direction)
        elif self._hist_mode == "week":
            d += timedelta(days=7 * direction)
        else:
            y, m = d.year, d.month + direction
            y, m = (y + 1, 1) if m == 13 else (y - 1, 12) if m == 0 else (y, m)
            last = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
            d = date(y, m, min(d.day, last))
        self._hist_sel = d
        self._render_hist()

    def _render_hist(self) -> None:
        today, sel, mode = date.today(), self._hist_sel, self._hist_mode
        q = self._hist_query.lower()

        meds = self.db.list_medications(self.user.id, only_active=False)
        meds_vis = [m for m in meds if q in m.name.lower()] if q else meds

        rotinas = self.db.list_routines(self.user.id, only_active=False)
        rotinas_vis = [r for r in rotinas if q in r.title.lower()] if q else rotinas

        if mode == "month":
            first = sel.replace(day=1)
            ini = cal.week_start(first)
            fim = cal.week_start(first + timedelta(days=32)) + timedelta(days=6)
        else:
            ini = cal.week_start(sel)
            fim = ini + timedelta(days=6)

        confs = self.db.list_confirmations_between(
            self.user.id,
            datetime.combine(ini, datetime.min.time()),
            datetime.combine(fim, datetime.max.time()),
        )
        routine_comps = self.db.list_routine_completions_between(self.user.id, ini, fim)

        dias = [ini + timedelta(days=i) for i in range((fim - ini).days + 1)]
        status = day_statuses(meds_vis, confs, dias, since=self.user.created_at.date())
        routine_days = {d for d in dias if routines_for_date(rotinas_vis, routine_comps, d)}

        if mode == "day":
            titulo = self._day_label(sel)
        elif mode == "week":
            f = cal.week_start(sel)
            titulo = f"{f.day} {MONTHS_ABBR_PT[f.month]} – {(f + timedelta(days=6)).day} {MONTHS_ABBR_PT[(f + timedelta(days=6)).month]}"
        else:
            titulo = f"{cal.MONTHS_PT[sel.month].capitalize()} {sel.year}"

        nav = ft.Row(
            [
                round_btn(ft.Icons.CHEVRON_LEFT_ROUNDED, lambda e: self._hist_step(-1)),
                txt(titulo, 18, titulo=True),
                round_btn(ft.Icons.CHEVRON_RIGHT_ROUNDED, lambda e: self._hist_step(1)),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        partes: list[ft.Control] = [
            toggle(
                [("day", "Dia"), ("week", "Semana"), ("month", "Mês")],
                mode,
                self._hist_set_mode,
                {"day": T.AMARELO, "week": T.VERDE_CLARO, "month": T.VERDE},
            ),
            nav,
        ]
        if mode == "week":
            partes.append(cal.week_strip(cal.week_start(sel), status, sel, today, self._hist_pick, routine_days))
        elif mode == "month":
            partes += [
                cal.month_paper(sel.year, sel.month, status, sel, today, self._hist_pick, routine_days),
                cal.legend(),
            ]

        doses = doses_for_date(meds_vis, sel)
        rotinas_dia = routines_for_date(rotinas_vis, routine_comps, sel)
        by_key = {(c.medication_id, c.scheduled_at): c for c in confs}

        total_dia = len(doses) + len(rotinas_dia)
        feitos_dia = (
            sum(1 for m, s in doses if (m.id, s) in by_key and by_key[(m.id, s)].status == "confirmed")
            + sum(1 for _, done in rotinas_dia if done)
        )

        cabeca = ft.Row(
            [txt(self._day_label(sel) if mode != "day" else "Agenda do dia", 18, titulo=True)]
            + ([chip(f"{feitos_dia}/{total_dia}", T.AMARELO)] if total_dia else []),
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        partes.append(cabeca)

        if rotinas_dia:
            for item, done in rotinas_dia:
                partes.append(self._routine_row(item, done, sel, self._render_hist))

        if doses:
            for m, s in doses:
                partes.append(self._dose_row(m, s, by_key.get((m.id, s)), self._render_hist))

        if not doses and not rotinas_dia:
            partes.append(
                card(
                    ft.Row(
                        [mascot("dorme", 90), txt("Sem remédio, exame ou consulta nesse dia.", 13, T.CINZA, bold=True, expand=True)],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    shadow=False,
                )
            )
        self._hist_body.controls = partes
        self._update()

    # ======================================================== MEUS CUIDADOS
    def _show_medications(self) -> None:
        if not self.user:
            return
        self._tab = 1
        self._render_nav()

        meds = self.db.list_medications(self.user.id, only_active=False)
        routines = self.db.list_routines(self.user.id, only_active=True)
        screen = MyMedicationsScreen(
            meds=meds,
            filtro_ativo=self._filtro_meds,
            on_new=lambda: self._show_new_item("remedio"),
            on_edit=self._show_edit_medication,
            on_delete=self._confirm_delete_med,
            on_toggle=self._toggle_medication,
            on_filter=self._set_filtro_meds,
            routines=routines,
            secao=self._secao_cuidados,
            on_secao=self._set_secao_cuidados,
            on_complete_routine=lambda it: self._complete_routine(it, self._show_medications),
            on_delete_routine=self._delete_routine,
            on_new_routine=lambda: self._show_new_item("exame"),
            on_edit_routine=self._show_edit_routine,
        )
        self._put([screen.build()], spacing=12)

    def _set_secao_cuidados(self, secao: str) -> None:
        self._secao_cuidados = secao
        self._show_medications()

    def _set_filtro_meds(self, ativo: bool) -> None:
        self._filtro_meds = ativo
        self._show_medications()

    def _toggle_medication(self, med: Medication) -> None:
        med.active = not med.active
        self.db.update_medication(med)
        snack(self.page, f"{med.name} {'retomado' if med.active else 'pausado'}!", T.VERDE if med.active else T.VERMELHO)

        async def _sincronizar():
            await self._cancelar_notificacoes_medicamento(med)
            await self._agendar_medicamento(med)

        self.page.run_task(_sincronizar)
        self._show_medications()

    def _show_new_item(self, initial_category: str = "remedio") -> None:
        if not self.user:
            return
        screen = NewMedicationScreen(
            page=self.page,
            user_id=self.user.id,
            on_save=self._save_medication,
            on_cancel=self._show_medications,
            on_save_routine=self._save_routine,
            initial_category=initial_category,
        )
        self._put([screen.build()], spacing=12)

    def _show_edit_medication(self, med: Medication) -> None:
        if not self.user:
            return
        screen = NewMedicationScreen(
            page=self.page,
            user_id=self.user.id,
            on_save=self._save_medication,
            on_cancel=self._show_medications,
            medication=med,
            on_delete=self._confirm_delete_med,
        )
        self._put([screen.build()], spacing=12)

    def _show_edit_routine(self, item: RoutineExam) -> None:
        if not self.user:
            return
        screen = NewMedicationScreen(
            page=self.page,
            user_id=self.user.id,
            on_save=self._save_medication,
            on_cancel=self._show_medications,
            on_save_routine=self._save_routine,
            routine=item,
            on_delete_routine=self._delete_routine,
        )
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
            if is_edit:
                await self._cancelar_notificacoes_medicamento(med)
            await self._agendar_medicamento(med)

        self.page.run_task(_agenda)
        self._secao_cuidados = "remedios"
        self._show_medications()

    def _save_routine(self, item: RoutineExam) -> None:
        is_edit = item.id > 0
        if is_edit:
            self.db.update_routine(item)
            snack(self.page, f"{item.title} atualizado!", T.VERDE)
        else:
            self.db.create_routine(item)
            snack(self.page, f"{item.title} agendado!", T.VERDE)

        async def _agenda_rot():
            await self._cancelar_rotina(item.id)
            await self._agendar_rotina(item)

        self.page.run_task(_agenda_rot)
        self._secao_cuidados = "rotinas"
        self._show_medications()

    def _delete_routine(self, item: RoutineExam) -> None:
        self.db.delete_routine(item.id)
        self.page.run_task(self._cancelar_rotina, item.id)
        snack(self.page, f"{item.title} removido.", T.VERMELHO)
        self._show_medications()

    def _confirm_delete_med(self, med: Medication) -> None:
        dialog = ft.AlertDialog(
            title=txt("Remover remédio?", 18, titulo=True),
            content=txt(f"Quer remover {med.name}?\nO histórico dele também vai.", 14, T.INK),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self._close_dialog()),
                ft.TextButton("Remover", on_click=lambda e, m=med: self._delete_med(m)),
            ],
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
        if hasattr(self.page, "show_dialog"):
            self.page.show_dialog(dialog)
        else:
            self.page.dialog = dialog
            dialog.open = True
            self.page.update()

    def _close_dialog(self) -> None:
        if hasattr(self.page, "pop_dialog"):
            self.page.pop_dialog()
        else:
            self.page.dialog.open = False
            self.page.update()

    # ======================================================== PERFIL
    def _salvar_foto_usuario(self, origem: str | None = None, dados_bytes: bytes | None = None) -> None:
        pasta = resolve_db_path().parent / "avatars"
        pasta.mkdir(parents=True, exist_ok=True)
        destino = pasta / f"perfil_{self.user.id}.png"
        if dados_bytes:
            destino.write_bytes(dados_bytes)
            self.user.avatar_path = f"data:image/png;base64,{base64.b64encode(dados_bytes).decode()}" if self.page.web else str(destino)
        elif origem:
            shutil.copyfile(origem, destino)
            self.user.avatar_path = str(destino)
        self.db.update_user(self.user)
        snack(self.page, "Foto atualizada!", T.VERDE)
        self._show_profile()

    def _escolher_foto_perfil(self, e) -> None:
        async def _abrir_picker():
            try:
                picker = ft.FilePicker()
                if inspect.iscoroutinefunction(picker.pick_files):
                    arquivos = await picker.pick_files(
                        allow_multiple=False,
                        file_type=ft.FilePickerFileType.IMAGE,
                        with_data=bool(self.page.web),
                    )
                    if arquivos:
                        arq = arquivos[0]
                        if getattr(arq, "bytes", None):
                            self._salvar_foto_usuario(dados_bytes=arq.bytes)
                        elif getattr(arq, "path", None):
                            self._salvar_foto_usuario(origem=arq.path)
                else:
                    def on_res(ev):
                        if ev.files:
                            arq = ev.files[0]
                            if getattr(arq, "path", None):
                                self._salvar_foto_usuario(origem=arq.path)

                    picker.on_result = on_res
                    self.page.overlay.append(picker)
                    self.page.update()
                    picker.pick_files(allow_multiple=False, file_type=ft.FilePickerFileType.IMAGE)
            except Exception as ex:
                print(f"[foto] erro ao abrir galeria: {ex!r}")
                snack(self.page, "Não consegui abrir a galeria agora.", T.VERMELHO)

        self.page.run_task(_abrir_picker)

    def _show_profile(self) -> None:
        u = self.user
        borda = ft.OutlineInputBorder(border_radius=18, side=ft.BorderSide(2.5, T.INK))
        borda_focus = ft.OutlineInputBorder(border_radius=18, side=ft.BorderSide(2.5, T.VERDE))
        nome = ft.TextField(
            label="Seu nome",
            value=u.name,
            border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus},
            bgcolor=T.BRANCO,
            on_change=self._on_name_change,
        )
        escolhas = ft.Row(
            [
                avatar(
                    p,
                    48,
                    selected=(u.avatar_path == p or (not u.avatar_path and p == AVATARS[0])),
                    on_click=lambda e, path=p: self._on_avatar(path),
                )
                for p in AVATARS
            ],
            wrap=True,
            spacing=8,
            run_spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
        )
        slider = ft.Slider(
            min=0.85,
            max=1.3,
            divisions=9,
            value=T.scale(),
            label="{value}×",
            active_color=T.VERDE,
            thumb_color=T.INK,
        )
        slider.on_change_end = self._on_font_end

        btn_foto = ft.Container(
            content=ft.Row(
                [ft.Icon(ft.Icons.CAMERA_ALT_ROUNDED, color=T.INK, size=18), txt("Usar minha foto", 13, T.INK, bold=True)],
                spacing=6,
                tight=True,
            ),
            bgcolor=T.BRANCO,
            border_radius=16,
            border=border(2),
            padding=pad(14, 8, 14, 8),
            on_click=self._escolher_foto_perfil,
        )

        topo = card(
            ft.Column(
                [
                    avatar(u.avatar_path, 112),
                    btn_foto,
                    txt(u.name or "Sem nome", 28, titulo=True),
                    txt(f"{u.level_title} · Nível {u.level} ({u.xp} XP)", 13, T.VERDE_ESC, bold=True),
                    ft.ProgressBar(value=u.level_progress, color=T.VERDE, bgcolor=T.BRANCO, height=8, border_radius=6),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
            bg=T.VERDE_CLARO,
            radius=28,
        )

        total_doses = self.db.count_confirmed_doses(u.id)
        total_exames = self.db.count_completed_routines(u.id)

        desbloqueadas, total_trofeus = contar_trofeus(total_doses, u.streak_days, total_exames)

        card_ofensiva = card(
            ft.Column(
                [
                    ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED, color=T.LARANJA, size=34),
                    txt(f"{u.streak_days}d", 14, T.INK, bold=True),
                    txt("Ofensiva", 10, T.CINZA, bold=True),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ),
            padding=8,
            radius=18,
        )
        card_ofensiva.expand = True

        card_gemas = card(
            ft.Column(
                [
                    ft.Icon(ft.Icons.DIAMOND_ROUNDED, color=T.AZUL, size=34),
                    txt(f"{u.gems}", 14, T.INK, bold=True),
                    txt("Gemas", 10, T.CINZA, bold=True),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ),
            padding=8,
            radius=18,
        )
        card_gemas.expand = True

        card_pontos = card(
            ft.Column(
                [
                    ft.Icon(ft.Icons.BOLT_ROUNDED, color=T.AMARELO, size=34),
                    txt(f"{u.xp} XP", 14, T.INK, bold=True),
                    txt("Pontos", 10, T.CINZA, bold=True),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ),
            padding=8,
            radius=18,
        )
        card_pontos.expand = True

        card_recompensas = card(
            ft.Column(
                [
                    ft.Icon(ft.Icons.EMOJI_EVENTS_ROUNDED, color=T.INK, size=34),
                    txt(f"{desbloqueadas}/{total_trofeus}", 14, T.INK, bold=True),
                    txt("Recompensas", 10, T.INK, bold=True),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ),
            bg=T.AMARELO,
            padding=8,
            radius=18,
            on_click=lambda e, td=total_doses, st=u.streak_days, te=total_exames: self._abrir_recompensas(td, st, te),
        )
        card_recompensas.expand = True

        resumo_duo = ft.Row(
            [card_ofensiva, card_gemas, card_pontos, card_recompensas],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=6,
        )

        self._put(
            [
                topo,
                resumo_duo,
                section_title(f"OU ESCOLHA UM AVATAR ({len(AVATARS)} OPÇÕES)"),
                card(ft.Column([escolhas], height=180, scroll=ft.ScrollMode.AUTO), padding=10),
                section_title("COMO A GENTE TE CHAMA?"),
                nome,
                section_title("PREFERÊNCIAS"),
                card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    txt("Avisar na hora do remédio", 14, bold=True, expand=True),
                                    ft.Switch(value=u.notifications_enabled, on_change=self._on_notif_change, active_color=T.VERDE),
                                ]
                            ),
                            txt("Tamanho das letras", 14, bold=True),
                            slider,
                        ],
                        spacing=4,
                    )
                ),
                big_button("Ver tour do app", lambda e: Tour(self.page).start(), T.VERDE_CLARO, T.INK, ft.Icons.EXPLORE_ROUNDED),
                card(
                    ft.Row(
                        [
                            mascot("feliz", 90),
                            ft.Column(
                                [
                                    txt("Tomô? v0.5", 20, titulo=True),
                                    txt("Copyright © 2026 Tomô?", 12, T.INK, leve=True),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    bg=T.AMARELO,
                    radius=24,
                ),
                ft.Container(height=8),
            ]
        )

    def _abrir_recompensas(self, total_doses: int, streak_days: int, total_exames: int) -> None:
        desbloqueadas, total = contar_trofeus(total_doses, streak_days, total_exames)
        dialog = ft.AlertDialog(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.EMOJI_EVENTS_ROUNDED, color=T.AMARELO, size=28),
                    txt("Recompensas", 22, T.INK, titulo=True, expand=True),
                    chip(f"{desbloqueadas}/{total}", T.AMARELO, T.INK),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            content=ft.Container(
                content=ft.Column(
                    [grade_trofeus(total_doses, streak_days, total_exames)],
                    scroll=ft.ScrollMode.AUTO,
                    spacing=10,
                ),
                width=330,
                height=390,
            ),
            bgcolor=T.CREME,
            shape=ft.RoundedRectangleBorder(radius=26),
            actions=[
                big_button("Fechar", lambda e: self._close_dialog(), T.VERDE, T.BRANCO, ft.Icons.CHECK_ROUNDED),
            ],
        )
        self._open_dialog(dialog)

    def _on_name_change(self, e) -> None:
        novo = (e.control.value or "").strip()
        if novo and novo != self.user.name:
            self.user.name = novo
            self.db.update_user(self.user)

    def _on_avatar(self, path: str) -> None:
        self.user.avatar_path = path
        self.db.update_user(self.user)
        self._show_profile()

    def _on_notif_change(self, e) -> None:
        self.user.notifications_enabled = bool(e.control.value)
        self.db.update_user(self.user)

        async def _do():
            if self.user.notifications_enabled:
                await self._iniciar_notificacoes()
            else:
                await self._cancelar_todas_notificacoes()

        self.page.run_task(_do)

    def _on_font_end(self, e) -> None:
        self.user.font_scale = float(e.control.value)
        T.set_scale(self.user.font_scale)
        self.db.update_user(self.user)
        self._show_profile()
