"""Tomô? — app de lembrete de remédio, sem formalismo: tomô? sim ou não."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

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
from tomo.services.schedule import (current_streak, day_statuses, day_summary,
                                    doses_for_date)

WEEKDAYS_PT = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MONTHS_ABBR_PT = ["", "jan", "fev", "mar", "abr", "mai", "jun",
                  "jul", "ago", "set", "out", "nov", "dez"]

FRASES = [
    "Bora cuidar de você hoje?", "Um passinho de cada vez, tá?",
    "Remedinho em dia, cabeça tranquila.", "Hoje o dia vai ser bom!",
    "Respira, toma e segue o baile.", "Cuidar de si também é trabalho.",
]
ACERTOS = ["Boa, {n}! Anotado!", "Isso aí, {n}!", "Show! Mais uma de boa.",
           "Arrasou, {n}!", "Fechou! Tá no jeito."]
NAO_TOMOU = ["Tudo bem, {n}. Anotei aqui.", "Sem stress! Anotado."]

TZ = ZoneInfo("America/Sao_Paulo")
NOTIF_TITLE = "Tomô? 💊"


class TomoApp:
    def __init__(self, db: Database | None = None) -> None:
        self.db = db or Database()
        self.page: ft.Page | None = None
        self.user: User | None = None
        self.notifications = ftn.Notifications()
        self._tab = 0
        self._hist_mode = "week"
        self._hist_sel = date.today()
        self._hist_query = ""
        self._hist_body = ft.Column(spacing=14)
        self.content = ft.Container()
        self.nav = ft.Container()

    # ======================================================== build / shell
    def build(self, page: ft.Page) -> None:
        self.page = page
        page.title = "Tomô?"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.bgcolor = T.CREME
        page.padding = 0
        page.fonts = T.FONTS
        page.theme = ft.Theme(color_scheme_seed=T.VERDE, font_family="Corpo")
        try:
            page.window.width, page.window.height = 400, 820
        except Exception:
            pass

        self.user = self.db.get_user()
        if self.user:
            T.set_scale(self.user.font_scale)

        self.content = ft.Container(expand=True, padding=pad(20, 8, 20, 0))
        self.nav = ft.Container(padding=pad(16, 6, 16, 12))

        if self.user:
            self._tab_change(0)
        else:
            self._show_onboarding()

        shell = ft.Column([self.content, self.nav], expand=True, spacing=0)
        page.add(shell)
        
        # Adiciona o overlay de notificações APENAS se não for web
        if not page.web and self.notifications not in page.overlay:
            page.overlay.append(self.notifications)

        # Pede permissão de notificação se já há usuário
        if self.user:
            page.run_task(self._iniciar_notificacoes)

    # ======================================================== notificações
    async def _iniciar_notificacoes(self) -> None:
        if self.page.web:
            return
        if not self.user or not self.user.notifications_enabled:
            return
        try:
            ok = await self.notifications.request_permissions()
            if not ok:
                return
            exato = True
            try:
                exato = await self.notifications.can_schedule_exact_alarms()
            except Exception:
                exato = False
            modo = (ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE
                    if exato else ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE)
            await self._reagendar_todas(modo)
        except Exception as e:
            print(f"[notificações] erro ao iniciar: {e}")

    async def _reagendar_todas(self, schedule_mode) -> None:
        if not self.user or not self.user.notifications_enabled:
            return
        for med in self.db.list_medications(self.user.id, only_active=True):
            await self._agendar_medicamento(med, schedule_mode)

    async def _agendar_medicamento(self, med: Medication, schedule_mode=None) -> None:
        if not self.user or not self.user.notifications_enabled:
            return
        if schedule_mode is None:
            schedule_mode = ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE
        now = datetime.now(TZ)
        for idx, t_str in enumerate(med.times):
            try:
                h, m = map(int, t_str.split(":"))
            except ValueError:
                continue
            when = datetime.combine(now.date(), time(h, m), tzinfo=TZ)
            if when <= now:
                when += timedelta(days=1)
            try:
                await self.notifications.schedule(
                    id=med.id * 100 + idx,
                    when=when,
                    title=NOTIF_TITLE,
                    body=f"Tá na hora do seu {med.name}"
                         + (f" ({med.dosage})" if med.dosage else "") + ".",
                    payload=f"med:{med.id}:{t_str}",
                    schedule_mode=schedule_mode,
                )
            except Exception as e:
                print(f"[notificações] erro {med.name} {t_str}: {e}")

    async def _cancelar_notificacao_dose(self, med: Medication, horario: str) -> None:
        if horario not in med.times:
            return
        try:
            await self.notifications.cancel(med.id * 100 + med.times.index(horario))
        except Exception:
            pass

    async def _cancelar_notificacoes_medicamento(self, med: Medication) -> None:
        for idx in range(len(med.times)):
            try:
                await self.notifications.cancel(med.id * 100 + idx)
            except Exception:
                pass

    async def _cancelar_todas_notificacoes(self) -> None:
        try:
            await self.notifications.cancel_all()
        except Exception:
            pass

    # ======================================================== navegação
    def _tab_change(self, i: int) -> None:
        if not self.user:
            return
        self._tab = i
        self._render_nav()
        [self._show_home, self._show_history, self._show_progress,
         self._show_medications, self._show_profile][i]()

    def _render_nav(self) -> None:
        itens = [
            (ft.Icons.HOME_ROUNDED, "Início", T.AMARELO),
            (ft.Icons.CALENDAR_MONTH_ROUNDED, "Histórico", T.ROSA),
            (ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED, "Progresso", T.LARANJA),
            (ft.Icons.MEDICATION_ROUNDED, "Remédios", T.AZUL),
            (ft.Icons.FACE_ROUNDED, "Perfil", T.VERDE),
        ]
        botoes = []
        for i, (icon, label, cor) in enumerate(itens):
            on = i == self._tab
            row = [ft.Icon(icon, color=T.INK if on else T.CREME, size=24)]
            if on:
                row.append(txt(label, 13, T.INK, bold=True))
            botoes.append(ft.Container(
                content=ft.Row(row, spacing=6, tight=True,
                               alignment=ft.MainAxisAlignment.CENTER),
                bgcolor=cor if on else None, border_radius=24,
                padding=pad(14 if on else 12, 10, 14 if on else 12, 10),
                on_click=lambda e, k=i: self._tab_change(k),
            ))
        self.nav.content = ft.Container(
            content=ft.Row(botoes, alignment=ft.MainAxisAlignment.SPACE_AROUND),
            bgcolor=T.INK, border_radius=34, padding=pad(6, 6, 6, 6),
            shadow=hard_shadow(3, T.alpha(T.INK, .25)),
        )

    def _put(self, controls: list[ft.Control], spacing: float = 14) -> None:
        self.content.content = ft.Column(controls, scroll=ft.ScrollMode.AUTO,
                                         spacing=spacing, expand=True)
        self._update()

    def _update(self) -> None:
        if self.page:
            self.page.update()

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
        oi = ("Bom dia," if 5 <= h < 12
              else "Boa tarde," if 12 <= h < 18
              else "Boa noite,")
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
    def _dose_row(self, med: Medication, sched: datetime, conf: DoseConfirmation | None,
                  after) -> ft.Control:
        status = conf.status if conf else "pending"
        now = datetime.now()
        future = sched > now + timedelta(hours=12)
        if status == "confirmed":
            sub, subc = f"tomou às {conf.confirmed_at:%H:%M}", T.VERDE_ESC
            botao = ft.Container(ft.Icon(ft.Icons.CHECK_ROUNDED, color=T.BRANCO, size=24),
                                 width=44, height=44, bgcolor=T.VERDE, border_radius=22,
                                 border=border(), alignment=ft.Alignment(0, 0))
            acao = lambda e: (self.db.undo_confirmation(med.id, sched), after())
        elif status == "skipped":
            sub, subc = "não tomou", T.LARANJA
            botao = ft.Container(ft.Icon(ft.Icons.CLOSE_ROUNDED, color=T.BRANCO, size=24),
                                 width=44, height=44, bgcolor=T.LARANJA, border_radius=22,
                                 border=border(), alignment=ft.Alignment(0, 0))
            acao = lambda e: (self.db.undo_confirmation(med.id, sched), after())
        else:
            atrasado = sched < now - timedelta(minutes=30)
            sub, subc = ("passou do horário" if atrasado else "ainda não tomou"), (
                T.ROSA if atrasado else T.CINZA)
            botao = ft.Container(width=44, height=44, bgcolor=T.BRANCO, border_radius=22,
                                 border=border(), alignment=ft.Alignment(0, 0))
            acao = None if future else (lambda e: self._responder(med, sched, True, after))
        botao.on_click = acao
        return card(
            ft.Row([
                med_icon(med, 52),
                ft.Column([
                    txt(med.name, 16, bold=True, max_lines=1),
                    txt(f"{sched:%H:%M}" + (f" · {med.dosage}" if med.dosage else ""),
                        12, T.CINZA),
                    txt(sub, 11, subc, bold=True),
                ], spacing=1, expand=True),
                botao,
            ], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=12),
            padding=12, radius=22,
        )

    def _responder(self, med: Medication, sched: datetime, tomou: bool, after) -> None:
        if tomou:
            self.db.confirm_dose(med.id, sched)
            snack(self.page, self._pick(ACERTOS), T.VERDE)
        else:
            self.db.skip_dose(med.id, sched)
            snack(self.page, self._pick(NAO_TOMOU), T.LARANJA)

        async def _cancela():
            await self._cancelar_notificacao_dose(med, sched.strftime("%H:%M"))
        self.page.run_task(_cancela)
        after()

    # ======================================================== INÍCIO
    def _show_home(self) -> None:
        today = date.today()
        now = datetime.now()
        meds = self.db.list_medications(self.user.id)
        confs = self.db.list_confirmations_between(
            self.user.id,
            datetime.combine(today, datetime.min.time()),
            datetime.combine(today, datetime.max.time()))
        by_key = {(c.medication_id, c.scheduled_at): c for c in confs}
        doses = doses_for_date(meds, today)
        resumo = day_summary(meds, confs, today)
        pendentes = [(m, s) for m, s in doses
                     if not by_key.get((m.id, s)) or by_key[(m.id, s)].status == "pending"]

        oi, nome = self._saudacao()
        topo = ft.Row([
            avatar(self.user.avatar_path, 54, on_click=lambda e: self._tab_change(4)),
            ft.Column([txt(oi, 13, T.CINZA, bold=True),
                       txt(nome + "!", 30, titulo=True)], spacing=-4, expand=True),
            chip(f"{WEEKDAYS_PT[today.weekday()][:3]}, {today.day} "
                 f"{MONTHS_ABBR_PT[today.month]}", T.CEU),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=10)

        if not doses:
            hero = card(ft.Column([
                mascot("dorme", 130),
                txt("Nada por aqui", 26, titulo=True),
                txt("Nenhum remédio cadastrado ainda.", 13, T.CINZA),
                big_button("Cadastrar remédio", lambda e: self._tab_change(3),
                           T.VERDE, T.BRANCO, ft.Icons.ADD_ROUNDED),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
                bg=T.CEU, radius=28)
        elif not pendentes:
            hero = card(ft.Row([mascot("comemora", 150), ft.Column([
                chip("TUDO CERTO", T.BRANCO), txt("Fechou o dia!", 28, titulo=True),
                txt(self._cumprimento_dia(), 12, T.INK, leve=True)],
                spacing=4, expand=True)],
                vertical_alignment=ft.CrossAxisAlignment.CENTER),
                bg=T.VERDE, radius=28, padding=14)
        else:
            med, sched = pendentes[0]
            agora = sched <= now + timedelta(minutes=45)
            hero = card(ft.Column([
                ft.Row([
                    ft.Column([
                        chip("AGORA" if agora else f"DAQUI A POUCO · {sched:%H:%M}",
                             T.BRANCO if agora else T.CEU),
                        txt("Tomô?", 46, titulo=True),
                        txt(med.display_name, 15, bold=True, max_lines=2),
                        txt(f"das {sched:%H:%M}", 12, T.INK, leve=True),
                    ], spacing=0, expand=True),
                    mascot("pergunta", 150),
                ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Row([
                    big_button("Tomei!",
                               lambda e, m=med, s=sched: self._responder(m, s, True, self._show_home),
                               T.VERDE, T.BRANCO, ft.Icons.CHECK_ROUNDED, expand=3),
                    big_button("Não tomei",
                               lambda e, m=med, s=sched: self._responder(m, s, False, self._show_home),
                               T.BRANCO, T.INK, ft.Icons.CLOSE_ROUNDED, expand=2),
                ], spacing=10),
            ], spacing=10), bg=T.AMARELO, radius=28, padding=16)

        segs = []
        for m, s in doses:
            st = by_key[(m.id, s)].status if (m.id, s) in by_key else "pending"
            cor = {"confirmed": T.VERDE, "skipped": T.LARANJA}.get(st, T.BRANCO)
            segs.append(ft.Container(expand=True, height=16, bgcolor=cor,
                                     border_radius=8, border=border(2)))
        progresso = ft.Column([
            ft.Row([txt("Seu dia", 18, titulo=True),
                    txt(f"{resumo['confirmed']} de {resumo['total']}", 14, bold=True)],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row(segs, spacing=5),
        ], spacing=8) if doses else ft.Container()

        lista = [self._dose_row(m, s, by_key.get((m.id, s)), self._show_home)
                 for m, s in doses]
        self._put([topo, hero, progresso,
                   txt("Hoje na agenda", 20, titulo=True) if doses else ft.Container(),
                   *lista, ft.Container(height=8)])

    # ======================================================== HISTÓRICO
    def _show_history(self) -> None:
        borda = ft.OutlineInputBorder(border_radius=22, side=ft.BorderSide(2.5, T.INK))
        borda_focus = ft.OutlineInputBorder(border_radius=22, side=ft.BorderSide(2.5, T.AZUL))
        busca = ft.TextField(
            hint_text="Buscar remédio", value=self._hist_query,
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus},
            bgcolor=T.BRANCO, text_size=14,
            content_padding=pad(14, 8, 14, 8),
            on_change=self._hist_search_change,
        )
        self._put([txt("Histórico", 34, titulo=True), busca, self._hist_body,
                   ft.Container(height=8)])
        self._render_hist()

    def _hist_search_change(self, e) -> None:
        self._hist_query = e.control.value or ""
        self._render_hist()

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
        meds = self.db.list_medications(self.user.id, only_active=False)
        if self._hist_query:
            q = self._hist_query.lower()
            meds_vis = [m for m in meds if q in m.name.lower()]
        else:
            meds_vis = meds

        if mode == "month":
            first = sel.replace(day=1)
            ini = cal.week_start(first)
            fim = cal.week_start(first + timedelta(days=32)) + timedelta(days=6)
        else:
            ini = cal.week_start(sel)
            fim = ini + timedelta(days=6)
        confs = self.db.list_confirmations_between(
            self.user.id, datetime.combine(ini, datetime.min.time()),
            datetime.combine(fim, datetime.max.time()))
        dias = [ini + timedelta(days=i) for i in range((fim - ini).days + 1)]
        status = day_statuses(meds_vis, confs, dias, since=self.user.created_at.date())

        if mode == "day":
            titulo = self._day_label(sel)
        elif mode == "week":
            f = cal.week_start(sel)
            titulo = (f"{f.day} {MONTHS_ABBR_PT[f.month]} – "
                      f"{(f + timedelta(days=6)).day} "
                      f"{MONTHS_ABBR_PT[(f + timedelta(days=6)).month]}")
        else:
            titulo = f"{cal.MONTHS_PT[sel.month].capitalize()} {sel.year}"
        nav = ft.Row([
            round_btn(ft.Icons.CHEVRON_LEFT_ROUNDED, lambda e: self._hist_step(-1)),
            txt(titulo, 18, titulo=True),
            round_btn(ft.Icons.CHEVRON_RIGHT_ROUNDED, lambda e: self._hist_step(1)),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
           vertical_alignment=ft.CrossAxisAlignment.CENTER)

        partes: list[ft.Control] = [
            toggle([("day", "Dia"), ("week", "Semana"), ("month", "Mês")], mode,
                   self._hist_set_mode,
                   {"day": T.AMARELO, "week": T.ROSA, "month": T.VERDE}),
            nav,
        ]
        if mode == "week":
            partes.append(cal.week_strip(cal.week_start(sel), status, sel, today,
                                         self._hist_pick))
        elif mode == "month":
            partes += [cal.month_paper(sel.year, sel.month, status, sel, today,
                                       self._hist_pick), cal.legend()]

        doses = doses_for_date(meds_vis, sel)
        by_key = {(c.medication_id, c.scheduled_at): c for c in confs}
        cabeca = ft.Row(
            [txt(self._day_label(sel) if mode != "day" else "Doses do dia", 18, titulo=True)]
            + ([chip(f"{sum(1 for m, s in doses if (m.id, s) in by_key and by_key[(m.id, s)].status == 'confirmed')}/{len(doses)}", T.AMARELO)]
               if doses else []),
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        partes.append(cabeca)
        if doses:
            for m, s in doses:
                partes.append(self._dose_row(m, s, by_key.get((m.id, s)), self._render_hist))
        else:
            partes.append(card(ft.Row([mascot("dorme", 90),
                                       txt("Sem remédio nesse dia.", 14, T.CINZA, bold=True)],
                                      alignment=ft.MainAxisAlignment.CENTER),
                               shadow=False))
        self._hist_body.controls = partes
        self._update()

    # ======================================================== PROGRESSO
    def _show_progress(self) -> None:
        today = date.today()
        meds = self.db.list_medications(self.user.id, only_active=False)
        ini = today - timedelta(days=60)
        confs = self.db.list_confirmations_between(
            self.user.id, datetime.combine(ini, datetime.min.time()),
            datetime.combine(today, datetime.max.time()))
        dias = [ini + timedelta(days=i) for i in range(61)]
        status = day_statuses(meds, confs, dias, since=self.user.created_at.date())
        streak = current_streak(status, today)

        semana = [today - timedelta(days=6 - i) for i in range(7)]
        by_key = {(c.medication_id, c.scheduled_at): c for c in confs}
        barras, tomadas, puladas, previstas = [], 0, 0, 0
        for d in semana:
            ds = doses_for_date(meds, d)
            ok = sum(1 for m, s in ds if (m.id, s) in by_key and by_key[(m.id, s)].status == "confirmed")
            sk = sum(1 for m, s in ds if (m.id, s) in by_key and by_key[(m.id, s)].status == "skipped")
            tomadas += ok
            puladas += sk
            if d <= today and d >= self.user.created_at.date():
                previstas += len(ds)
            frac = ok / len(ds) if ds else 0
            cor = T.CREME if not ds else T.VERDE if frac == 1 else T.AMARELO if frac > 0 else T.ROSA
            barras.append(ft.Column([
                txt(str(ok) if ds else "", 12, bold=True),
                ft.Container(width=34, height=max(10, 110 * frac), bgcolor=cor,
                             border_radius=12, border=border(2.5) if ds else None),
                txt(cal.WEEKDAY_LETTERS[(d.weekday() + 1) % 7], 12,
                    T.ROSA if d == today else T.CINZA, bold=True),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.END, spacing=4, expand=True, height=160))
        adesao = round(100 * tomadas / previstas) if previstas else 0

        if streak >= 3:
            msg = f"{streak} dias seguidos. Tá voando, {self.user.first_name}!"
        elif streak >= 1:
            msg = "Boa! Bora emendar mais um dia."
        else:
            msg = "Hoje é um ótimo dia pra começar a sequência."
        destaque = card(ft.Row([
            mascot("comemora" if streak else "feliz", 140),
            ft.Column([chip("SEQUÊNCIA", T.BRANCO),
                       txt(str(streak), 64, titulo=True, height=1.0),
                       txt("dias seguidos" if streak != 1 else "dia seguido", 14, bold=True),
                       txt(msg, 11, T.INK, leve=True)], spacing=2, expand=True),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bg=T.LARANJA, radius=28, padding=14)

        def mini(valor, rotulo, cor):
            return card(ft.Column([txt(valor, 26, titulo=True),
                                   txt(rotulo, 11, bold=True)], spacing=0,
                                  horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        bg=cor, padding=12, radius=20)

        self._put([
            txt("Seu progresso", 34, titulo=True), destaque,
            txt("Últimos 7 dias", 20, titulo=True),
            card(ft.Row(barras, vertical_alignment=ft.CrossAxisAlignment.END, spacing=2),
                 padding=14),
            ft.Row([
                ft.Container(mini(str(tomadas), "tomadas", T.VERDE), expand=True),
                ft.Container(mini(f"{adesao}%", "em dia", T.AMARELO), expand=True),
                ft.Container(mini(str(puladas), "puladas", T.ROSA), expand=True),
            ], spacing=10),
            ft.Container(height=8),
        ])

    # ======================================================== MEUS REMÉDIOS
    def _show_medications(self) -> None:
        if not self.user:
            return
        meds = self.db.list_medications(self.user.id, only_active=False)
        screen = MyMedicationsScreen(
            meds=meds,
            on_new=self._show_new_medication,
            on_delete=self._confirm_delete_med,
        )
        self._put([screen.build()], spacing=12)

    def _show_new_medication(self) -> None:
        if not self.user:
            return
        screen = NewMedicationScreen(
            user_id=self.user.id,
            on_save=self._save_medication,
            on_cancel=self._show_medications,
        )
        self._put([screen.build()], spacing=12)

    def _save_medication(self, med: Medication) -> None:
        self.db.create_medication(med)
        snack(self.page, f"{med.name} cadastrado!", T.VERDE)

        async def _agenda():
            await self._agendar_medicamento(med)
        self.page.run_task(_agenda)
        self._show_medications()

    def _confirm_delete_med(self, med: Medication) -> None:
        dialog = ft.AlertDialog(
            title=txt("Remover remédio?", 18, titulo=True),
            content=txt(f"Quer remover {med.name}?\nO histórico dele também vai.",
                        14, T.INK),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self._close_dialog()),
                ft.TextButton("Remover",
                              on_click=lambda e, m=med: self._delete_med(m)),
            ],
        )
        self._open_dialog(dialog)

    def _delete_med(self, med: Medication) -> None:
        async def _do():
            await self._cancelar_notificacoes_medicamento(med)
            self.db.delete_medication(med.id)
            self._close_dialog()
            snack(self.page, f"{med.name} removido.", T.LARANJA)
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
    def _show_profile(self) -> None:
        u = self.user
        borda = ft.OutlineInputBorder(border_radius=18, side=ft.BorderSide(2.5, T.INK))
        borda_focus = ft.OutlineInputBorder(border_radius=18, side=ft.BorderSide(2.5, T.AZUL))
        nome = ft.TextField(
            label="Seu nome", value=u.name,
            border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus},
            bgcolor=T.BRANCO, on_change=self._on_name_change,
        )
        escolhas = ft.Row([
            avatar(p, 50,
                   selected=(u.avatar_path == p or (not u.avatar_path and p == AVATARS[0])),
                   on_click=lambda e, path=p: self._on_avatar(path)) for p in AVATARS
        ], wrap=True, spacing=4, run_spacing=4, alignment=ft.MainAxisAlignment.CENTER)
        slider = ft.Slider(min=0.85, max=1.3, divisions=9, value=T.scale(),
                           label="{value}×", active_color=T.VERDE, thumb_color=T.INK)
        slider.on_change_end = self._on_font_end
        topo = card(ft.Column([
            avatar(u.avatar_path, 110),
            txt(u.name or "Sem nome", 30, titulo=True),
            txt("Seus dados ficam só no seu celular.", 12, T.INK, leve=True),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2),
            bg=T.CEU, radius=28)
        self._put([
            topo,
            section_title("ESCOLHE SUA CARINHA"), card(escolhas, padding=10),
            section_title("COMO A GENTE TE CHAMA?"), nome,
            section_title("PREFERÊNCIAS"),
            card(ft.Column([
                ft.Row([txt("Avisar na hora do remédio", 14, bold=True, expand=True),
                        ft.Switch(value=u.notifications_enabled,
                                  on_change=self._on_notif_change,
                                  active_color=T.VERDE)]),
                txt("Tamanho das letras", 14, bold=True), slider,
            ], spacing=4)),
            card(ft.Row([mascot("feliz", 90), ft.Column([
                txt("Tomô? v0.2", 20, titulo=True),
                txt("Copyright © 2026 Tomô?", 12, T.INK, leve=True)],
                spacing=2, expand=True)],
                vertical_alignment=ft.CrossAxisAlignment.CENTER),
                bg=T.AMARELO, radius=24),
            ft.Container(height=8),
        ])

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