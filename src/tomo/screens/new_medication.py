"""Formulário de cadastro de remédio."""
from __future__ import annotations

from datetime import datetime
from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.components.ui import big_button, border, card, image, txt
from tomo.models.medication import Medication

ICONES = ["capsula", "redondo", "gotas", "sol", "lua", "xarope", "coracao", "folha"]
CORES = [T.VERDE, T.VERDE_CLARO, T.AMARELO, T.VERMELHO]

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]  # 0 = segunda
ATALHOS = [("Todo dia", set(range(7))), ("Dias úteis", set(range(5))),
           ("Fim de semana", {5, 6}), ("Só hoje", set())]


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
    def __init__(self, page: ft.Page, user_id: int,
                 on_save: Callable[[Medication], None],
                 on_cancel: Callable[[], None],
                 medication: Medication | None = None,
                 on_delete: Callable[[Medication], None] | None = None) -> None:
        self.page = page
        self.user_id = user_id
        self.on_save = on_save
        self.on_cancel = on_cancel
        self.on_delete = on_delete
        self.medication = medication

        agora = datetime.now()

        nome_val = medication.name if medication else ""
        dosagem_val = medication.dosage if medication else ""

        h_val, m_val = f"{agora.hour:02d}", f"{agora.minute:02d}"
        if medication and medication.time_str:
            try:
                h_val, m_val = medication.time_str.split(":")
            except ValueError: pass

        self._dias = ler_dias(medication.repeat_days if medication else "all")
        self._icon = medication.icon if medication else ICONES[0]
        self._color = medication.color if medication else CORES[0]

        borda = ft.OutlineInputBorder(border_radius=14, side=ft.BorderSide(2, T.INK))
        borda_style = {ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda}

        self.nome = ft.TextField(label="Nome do medicamento", value=nome_val, hint_text="Ex: Losartana", bgcolor=T.BRANCO, border=borda_style, text_size=14)
        self.dosagem = ft.TextField(label="Dosagem (opcional)", value=dosagem_val, hint_text="Ex: 50mg", bgcolor=T.BRANCO, border=borda_style, text_size=14)
        self.obs = ft.TextField(label="Observações (opcional)", hint_text="Ex: tomar com água", bgcolor=T.BRANCO, border=borda_style, text_size=14)

        def campo_numero(rotulo: str, valor: str) -> ft.TextField:
            return ft.TextField(
                label=rotulo, value=valor, width=100, text_size=18,
                text_align=ft.TextAlign.CENTER, keyboard_type=ft.KeyboardType.NUMBER,
                input_filter=ft.NumbersOnlyInputFilter(), bgcolor=T.BRANCO, border=borda_style)

        self.hora = campo_numero("Hora", h_val)
        self.minuto = campo_numero("Min", m_val)
        self._dias_row = ft.Row(wrap=True, spacing=6, run_spacing=6, alignment=ft.MainAxisAlignment.CENTER)
        self._atalhos_row = ft.Row(wrap=True, spacing=6, run_spacing=6, alignment=ft.MainAxisAlignment.CENTER)

        self._icon_row = ft.Row(wrap=True, spacing=8, run_spacing=8, alignment=ft.MainAxisAlignment.CENTER)
        self._color_row = ft.Row(wrap=True, spacing=8, run_spacing=8, alignment=ft.MainAxisAlignment.CENTER)

    def build(self) -> ft.Control:
        self._render_pickers()
        self._render_dias()
        titulo = "Editar Remédio" if self.medication else "Novo Remédio"

        # Frasco centralizado
        imagem_topo = ft.Row([
            image("/images/frasco.svg", height=120)
        ], alignment=ft.MainAxisAlignment.CENTER) if not self.medication else ft.Container()

        # Só aparece ao editar um remédio já existente
        botao_remover = (
            [big_button("Remover remédio", lambda e: self.on_delete(self.medication), T.VERMELHO, T.BRANCO)]
            if self.medication and self.on_delete else []
        )

        return ft.Column(
            [
                ft.Row([
                    ft.IconButton(ft.Icons.ARROW_BACK, icon_color=T.INK, on_click=lambda e: self.on_cancel()),
                    txt(titulo, 22, titulo=True, expand=True),
                ], alignment=ft.MainAxisAlignment.START),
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
                big_button("✓ Salvar Remédio", self._salvar, T.VERDE, T.BRANCO),
                big_button("Cancelar", lambda e: self.on_cancel(), T.BRANCO, T.INK),
                *botao_remover,
                ft.Container(height=20),
            ],
            spacing=14,
            scroll=ft.ScrollMode.AUTO
        )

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

    def _salvar(self, e) -> None:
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
        if self.medication:  # editar não deve reativar nem mudar a data de criação
            med.active = self.medication.active
            med.created_at = self.medication.created_at
        self.on_save(med)