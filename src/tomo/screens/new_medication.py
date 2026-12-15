"""Formulário unificado de cadastro: Remédio, Exame de Rotina ou Consulta."""
from __future__ import annotations

from datetime import date, datetime
from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.components.ui import big_button, border, hero_illustration, image, pad, txt
from tomo.models.medication import Medication
from tomo.models.routine import RoutineExam

ICONES = ["capsula", "redondo", "gotas", "sol", "lua", "xarope", "coracao", "folha"]
CORES = [T.VERDE, T.VERDE_CLARO, T.AMARELO, T.VERMELHO]

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
ATALHOS = [
    ("Todo dia", set(range(7))),
    ("Dias úteis", set(range(5))),
    ("Fim de semana", {5, 6}),
    ("Só hoje", set()),
]

ATALHOS_ROTINA = [
    ("Só 1 vez", 0, "none"),
    ("1 semana", 1, "weeks"),
    ("15 dias", 15, "days"),
    ("1 mês", 1, "months"),
    ("3 meses", 3, "months"),
    ("6 meses", 6, "months"),
    ("1 ano", 12, "months"),
]

UNIDADES_ROTINA = [
    ("none", "Não repetir"),
    ("days", "Dias"),
    ("weeks", "Semanas"),
    ("months", "Meses"),
]


def ler_dias(valor: str) -> set[int]:
    fixos = {"all": set(range(7)), "weekdays": set(range(5)), "weekends": {5, 6}, "none": set()}
    if valor in fixos:
        return set(fixos[valor])
    return {int(d) for d in valor.split(",") if d.isdigit()}


def salvar_dias(dias: set[int]) -> str:
    for nome, grupo in (("all", set(range(7))), ("weekdays", set(range(5))),
                        ("weekends", {5, 6}), ("none", set())):
        if dias == grupo:
            return nome
    return ",".join(str(d) for d in sorted(dias))


def ler_numero(valor: str | None, maximo: int) -> int | None:
    texto = (valor or "").strip()
    if not texto.isdecimal() or int(texto) > maximo:
        return None
    return int(texto)


class NewMedicationScreen:
    def __init__(
        self,
        page: ft.Page,
        user_id: int,
        on_save: Callable[[Medication], None],
        on_cancel: Callable[[], None],
        medication: Medication | None = None,
        on_delete: Callable[[Medication], None] | None = None,
        on_save_routine: Callable[[RoutineExam], None] | None = None,
        initial_category: str = "remedio",
        routine: RoutineExam | None = None,
        on_delete_routine: Callable[[RoutineExam], None] | None = None,
    ) -> None:
        self.page = page
        self.user_id = user_id
        self.on_save = on_save
        self.on_cancel = on_cancel
        self.on_delete = on_delete
        self.on_save_routine = on_save_routine
        self.on_delete_routine = on_delete_routine
        self.medication = medication
        self.routine = routine

        if medication:
            self._categoria = "remedio"
        elif routine:
            self._categoria = routine.kind
        else:
            self._categoria = initial_category

        agora = datetime.now()
        hoje = date.today()

        nome_val = medication.name if medication else ""
        dosagem_val = medication.dosage if medication else ""

        h_val, m_val = f"{agora.hour:02d}", f"{agora.minute:02d}"
        if medication and medication.time_str:
            try:
                h_val, m_val = medication.time_str.split(":")
            except ValueError:
                pass

        self._dias = ler_dias(medication.repeat_days if medication else "all")
        self._icon = medication.icon if medication else ICONES[0]
        self._color = medication.color if medication else CORES[0]

        borda = ft.OutlineInputBorder(border_radius=14, side=ft.BorderSide(2, T.INK))
        borda_style = {ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda}

        # Campos de Remédio
        self.nome = ft.TextField(label="Nome do medicamento", value=nome_val, hint_text="Ex: Losartana", bgcolor=T.BRANCO, border=borda_style, text_size=14)
        self.dosagem = ft.TextField(label="Dosagem (opcional)", value=dosagem_val, hint_text="Ex: 50mg", bgcolor=T.BRANCO, border=borda_style, text_size=14)
        self.obs = ft.TextField(label="Observações (opcional)", hint_text="Ex: tomar com água", bgcolor=T.BRANCO, border=borda_style, text_size=14)

        def campo_numero(rotulo: str, valor: str) -> ft.TextField:
            return ft.TextField(
                label=rotulo, value=valor, width=100, text_size=18,
                text_align=ft.TextAlign.CENTER, keyboard_type=ft.KeyboardType.NUMBER,
                input_filter=ft.NumbersOnlyInputFilter(), bgcolor=T.BRANCO, border=borda_style,
            )

        self.hora = campo_numero("Hora", h_val)
        self.minuto = campo_numero("Min", m_val)
        self._dias_row = ft.Row(wrap=True, spacing=6, run_spacing=6, alignment=ft.MainAxisAlignment.CENTER)
        self._atalhos_row = ft.Row(wrap=True, spacing=6, run_spacing=6, alignment=ft.MainAxisAlignment.CENTER)
        self._icon_row = ft.Row(wrap=True, spacing=8, run_spacing=8, alignment=ft.MainAxisAlignment.CENTER)
        self._color_row = ft.Row(wrap=True, spacing=8, run_spacing=8, alignment=ft.MainAxisAlignment.CENTER)

        # Campos de Exame / Consulta
        self._rep_val = routine.repeat_value if routine else 1
        self._rep_unit = routine.repeat_unit if routine else "months"

        self.rotina_titulo = ft.TextField(
            label="Nome do exame ou consulta",
            value=routine.title if routine else "",
            hint_text="Ex: Hemograma / Cardiologista",
            bgcolor=T.BRANCO,
            border=borda_style,
            text_size=14,
        )
        self.rotina_local = ft.TextField(
            label="Médico ou laboratório (opcional)",
            value=routine.location if (routine and routine.location) else "",
            hint_text="Ex: Lab / Dra. Clara",
            bgcolor=T.BRANCO,
            border=borda_style,
            text_size=14,
        )
        self.rotina_data = ft.TextField(
            label="Data (DD/MM/AAAA)",
            value=f"{routine.next_date:%d/%m/%Y}" if routine else f"{hoje:%d/%m/%Y}",
            bgcolor=T.BRANCO,
            border=borda_style,
            text_size=14,
        )
        self.rotina_hora = ft.TextField(
            label="Horário (HH:MM)",
            value=routine.time_str if routine else "08:00",
            width=130,
            bgcolor=T.BRANCO,
            border=borda_style,
            text_size=14,
        )
        self.rotina_num = ft.TextField(
            label="A cada",
            value=str(max(1, self._rep_val)),
            width=90,
            text_align=ft.TextAlign.CENTER,
            keyboard_type=ft.KeyboardType.NUMBER,
            input_filter=ft.NumbersOnlyInputFilter(),
            bgcolor=T.BRANCO,
            border=borda_style,
            on_change=self._on_rotina_num_change,
        )
        self.rotina_num.visible = self._rep_unit != "none"
        self._rotina_atalhos_row = ft.Row(wrap=True, spacing=6, run_spacing=6)
        self._rotina_units_row = ft.Row(wrap=True, spacing=6, run_spacing=6)

        self._cat_row = ft.Row(spacing=8)
        self._form_box = ft.Column(spacing=14)
        self._titulo_txt = txt("Novo Cuidado", 22, titulo=True, expand=True)

    def build(self) -> ft.Control:
        self._render_categorias()
        self._render_form()

        seletor_topo = self._cat_row if (not self.medication and not self.routine) else ft.Container()

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.IconButton(ft.Icons.ARROW_BACK, icon_color=T.INK, on_click=lambda e: self.on_cancel()),
                        self._titulo_txt,
                    ],
                    alignment=ft.MainAxisAlignment.START,
                ),
                seletor_topo,
                self._form_box,
                ft.Container(height=20),
            ],
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
        )

    def _render_categorias(self) -> None:
        opcoes = [
            ("remedio", "Remédio", ft.Icons.MEDICATION_ROUNDED),
            ("exame", "Exame", ft.Icons.BIOTECH_ROUNDED),
            ("consulta", "Consulta", ft.Icons.MEDICAL_SERVICES_ROUNDED),
        ]
        self._cat_row.controls = [
            ft.Container(
                content=ft.Column(
                    [
                        ft.Icon(ic, color=T.BRANCO if self._categoria == key else T.INK, size=26),
                        txt(label, 13, T.BRANCO if self._categoria == key else T.INK, bold=True),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4,
                ),
                bgcolor=T.VERDE if self._categoria == key else T.BRANCO,
                border=border(2.5),
                border_radius=18,
                padding=pad(8, 10, 8, 10),
                expand=True,
                on_click=lambda e, k=key: self._set_categoria(k),
            )
            for key, label, ic in opcoes
        ]

    def _set_categoria(self, cat: str) -> None:
        self._categoria = cat
        self._render_categorias()
        self._render_form()
        self._cat_row.update()
        self._titulo_txt.update()
        self._form_box.update()

    def _render_form(self) -> None:
        if self._categoria == "remedio":
            self._titulo_txt.value = "Editar Remédio" if self.medication else "Novo Remédio"
            self._render_pickers()
            self._render_dias()

            imagem_topo = (
                ft.Row([hero_illustration("remedio", height=110)], alignment=ft.MainAxisAlignment.CENTER)
                if not self.medication
                else ft.Container()
            )
            botao_remover = (
                [big_button("Remover remédio", lambda e: self.on_delete(self.medication), T.VERMELHO, T.BRANCO)]
                if self.medication and self.on_delete
                else []
            )
            self._form_box.controls = [
                imagem_topo,
                self.nome,
                self.dosagem,
                txt("Horários", 12, T.INK, bold=True),
                ft.Row([self.hora, txt(":", 20, bold=True), self.minuto], spacing=10),
                txt("Repetir em", 12, T.INK, bold=True),
                self._dias_row,
                self._atalhos_row,
                txt("Ícone e cor", 12, T.INK, bold=True),
                self._icon_row,
                self._color_row,
                self.obs,
                big_button("✓ Salvar Remédio", self._salvar_remedio, T.VERDE, T.BRANCO),
                big_button("Cancelar", lambda e: self.on_cancel(), T.BRANCO, T.INK),
                *botao_remover,
            ]
        else:
            eh_exame = self._categoria == "exame"
            if self.routine:
                self._titulo_txt.value = "Editar Exame" if eh_exame else "Editar Consulta"
            else:
                self._titulo_txt.value = "Novo Exame de Rotina" if eh_exame else "Nova Consulta"

            self.rotina_titulo.label = "Nome do exame" if eh_exame else "Especialidade / Consulta"
            self.rotina_titulo.hint_text = "Ex: Hemograma / Glicemia" if eh_exame else "Ex: Cardiologista / Dentista"
            self._render_rotina_opcoes()

            imagem_topo_rot = (
                ft.Row(
                    [hero_illustration("exame" if eh_exame else "consulta", height=110)],
                    alignment=ft.MainAxisAlignment.CENTER,
                )
                if not self.routine
                else ft.Container()
            )

            botao_remover_rot = (
                [big_button("Remover rotina", lambda e: self.on_delete_routine(self.routine), T.VERMELHO, T.BRANCO)]
                if self.routine and self.on_delete_routine
                else []
            )

            self._form_box.controls = [
                imagem_topo_rot,
                self.rotina_titulo,
                self.rotina_local,
                ft.Row([ft.Container(self.rotina_data, expand=True), self.rotina_hora], spacing=10),
                txt("Repetir rotina (atalhos)", 12, T.INK, bold=True),
                self._rotina_atalhos_row,
                txt("Ou personalize o intervalo", 12, T.INK, bold=True),
                ft.Row(
                    [self.rotina_num, ft.Container(self._rotina_units_row, expand=True)],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                big_button(
                    "✓ Salvar Exame" if eh_exame else "✓ Salvar Consulta",
                    self._salvar_rotina,
                    T.VERDE,
                    T.BRANCO,
                ),
                big_button("Cancelar", lambda e: self.on_cancel(), T.BRANCO, T.INK),
                *botao_remover_rot,
            ]

    # ---------------- helpers Remédio ----------------
    def _render_pickers(self) -> None:
        self._icon_row.controls = [
            ft.Container(
                content=image(f"/icons/{k}.svg", 28, 28), width=44, height=44, border_radius=22,
                bgcolor=T.alpha(self._color, 0.3) if k == self._icon else T.BRANCO,
                border=border(2, T.INK) if k == self._icon else border(1, T.CINZA),
                alignment=ft.Alignment(0, 0), on_click=lambda e, key=k: self._set_icon(key),
            ) for k in ICONES
        ]
        self._color_row.controls = [
            ft.Container(
                width=32, height=32, bgcolor=c, border_radius=16,
                border=border(3, T.INK) if c == self._color else border(1, T.CINZA),
                on_click=lambda e, col=c: self._set_color(col),
            ) for c in CORES
        ]

    def _botao(self, rotulo: str, marcado: bool, acao) -> ft.Control:
        return ft.Container(
            content=txt(rotulo, 12, T.BRANCO if marcado else T.INK, bold=True),
            bgcolor=T.VERDE if marcado else T.BRANCO, border=border(2, T.INK),
            border_radius=18, padding=ft.Padding(12, 8, 12, 8), on_click=acao,
        )

    def _render_dias(self) -> None:
        self._dias_row.controls = [
            self._botao(nome, i in self._dias, lambda e, d=i: self._set_dias(self._dias ^ {d}))
            for i, nome in enumerate(DIAS)
        ]
        self._atalhos_row.controls = [
            self._botao(nome, self._dias == grupo, lambda e, g=grupo: self._set_dias(set(g)))
            for nome, grupo in ATALHOS
        ]

    def _set_dias(self, dias: set[int]) -> None:
        self._dias = dias
        self._render_dias()
        self._dias_row.update()
        self._atalhos_row.update()

    def _set_icon(self, key: str) -> None:
        self._icon = key
        self._render_pickers()
        self._icon_row.update()
        self._color_row.update()

    def _set_color(self, col: str) -> None:
        self._color = col
        self._render_pickers()
        self._icon_row.update()
        self._color_row.update()

    def _salvar_remedio(self, e) -> None:
        nome = (self.nome.value or "").strip()
        if not nome:
            self.nome.error_text = "O nome é obrigatório."
            self.nome.update()
            return
        self.nome.error_text = None
        self.nome.update()

        h = ler_numero(self.hora.value, 23)
        m = ler_numero(self.minuto.value, 59)
        self.hora.error_text = None if h is not None else "0 a 23"
        self.minuto.error_text = None if m is not None else "0 a 59"
        self.hora.update()
        self.minuto.update()
        if h is None or m is None:
            return
        time_str = f"{h:02d}:{m:02d}"

        med = Medication(
            id=self.medication.id if self.medication else 0,
            user_id=self.user_id,
            name=nome,
            dosage=(self.dosagem.value or "").strip() or None,
            time_str=time_str,
            repeat_days=salvar_dias(self._dias),
            sound="default",
            icon=self._icon,
            color=self._color,
        )
        if self.medication:
            med.active = self.medication.active
            med.created_at = self.medication.created_at
        self.on_save(med)

    # ---------------- helpers Exame / Consulta ----------------
    def _render_rotina_opcoes(self) -> None:
        self._rotina_atalhos_row.controls = [
            self._botao(
                label,
                (self._rep_val == v and self._rep_unit == u),
                lambda e, val=v, unit=u: self._set_rotina_atalho(val, unit),
            )
            for label, v, u in ATALHOS_ROTINA
        ]
        self._rotina_units_row.controls = [
            self._botao(label, self._rep_unit == u, lambda e, unit=u: self._set_rotina_unit(unit))
            for u, label in UNIDADES_ROTINA
        ]

    def _set_rotina_atalho(self, val: int, unit: str) -> None:
        self._rep_val, self._rep_unit = val, unit
        self.rotina_num.value = str(max(1, val))
        self.rotina_num.visible = unit != "none"
        self._render_rotina_opcoes()
        self._rotina_atalhos_row.update()
        self._rotina_units_row.update()
        self.rotina_num.update()

    def _set_rotina_unit(self, unit: str) -> None:
        self._rep_unit = unit
        if unit != "none" and self._rep_val <= 0:
            v = (self.rotina_num.value or "").strip()
            self._rep_val = int(v) if v.isdigit() and int(v) > 0 else 1
        self.rotina_num.visible = unit != "none"
        self._render_rotina_opcoes()
        self._rotina_atalhos_row.update()
        self._rotina_units_row.update()
        self.rotina_num.update()

    def _on_rotina_num_change(self, e) -> None:
        v = (self.rotina_num.value or "").strip()
        if v.isdigit():
            self._rep_val = int(v)
            self._render_rotina_opcoes()
            self._rotina_atalhos_row.update()

    def _salvar_rotina(self, e) -> None:
        nome = (self.rotina_titulo.value or "").strip()
        if not nome:
            self.rotina_titulo.error_text = "Digite o nome do exame ou consulta."
            self.rotina_titulo.update()
            return
        self.rotina_titulo.error_text = None

        try:
            dt = datetime.strptime((self.rotina_data.value or "").strip(), "%d/%m/%Y").date()
        except ValueError:
            self.rotina_data.error_text = "Use DD/MM/AAAA"
            self.rotina_data.update()
            return
        self.rotina_data.error_text = None

        hora_raw = (self.rotina_hora.value or "08:00").strip()
        partes_h = hora_raw.split(":")
        if len(partes_h) != 2 or not partes_h[0].isdigit() or not partes_h[1].isdigit():
            self.rotina_hora.error_text = "HH:MM"
            self.rotina_hora.update()
            return
        hh, mm = int(partes_h[0]), int(partes_h[1])
        if hh > 23 or mm > 59:
            self.rotina_hora.error_text = "HH:MM"
            self.rotina_hora.update()
            return
        self.rotina_hora.error_text = None

        item = RoutineExam(
            id=self.routine.id if self.routine else 0,
            user_id=self.user_id,
            title=nome,
            kind=self._categoria,
            location=(self.rotina_local.value or "").strip() or None,
            next_date=dt,
            time_str=f"{hh:02d}:{mm:02d}",
            repeat_value=0 if self._rep_unit == "none" else max(1, self._rep_val),
            repeat_unit=self._rep_unit,
            icon="biotech" if self._categoria == "exame" else "medico",
            color=T.VERDE_CLARO if self._categoria == "exame" else T.CEU,
        )
        if self.routine:
            item.active = self.routine.active
            item.completed_count = self.routine.completed_count
            item.created_at = self.routine.created_at
        if self.on_save_routine:
            self.on_save_routine(item)
