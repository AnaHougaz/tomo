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

REPEAT_OPTIONS = [
    ft.dropdown.Option("all", "Todo dia"),
    ft.dropdown.Option("weekdays", "Dias úteis (seg-sex)"),
    ft.dropdown.Option("weekends", "Fim de semana (sáb-dom)"),
    ft.dropdown.Option("0", "Toda segunda-feira"),
    ft.dropdown.Option("1", "Toda terça-feira"),
    ft.dropdown.Option("2", "Toda quarta-feira"),
    ft.dropdown.Option("3", "Toda quinta-feira"),
    ft.dropdown.Option("4", "Toda sexta-feira"),
    ft.dropdown.Option("5", "Todo sábado"),
    ft.dropdown.Option("6", "Todo domingo"),
    ft.dropdown.Option("none", "Nunca (só hoje)"),
]

class NewMedicationScreen:
    def __init__(self, page: ft.Page, user_id: int,
                 on_save: Callable[[Medication], None],
                 on_cancel: Callable[[], None],
                 medication: Medication | None = None) -> None:
        self.page = page
        self.user_id = user_id
        self.on_save = on_save
        self.on_cancel = on_cancel
        self.medication = medication

        agora = datetime.now()
        
        nome_val = medication.name if medication else ""
        dosagem_val = medication.dosage if medication else ""
        
        h_val, m_val = f"{agora.hour:02d}", f"{(agora.minute // 5) * 5:02d}"
        if medication and medication.time_str:
            try:
                h_val, m_val = medication.time_str.split(":")
            except ValueError: pass
                
        repeat_val = medication.repeat_days if medication else "all"
        self._icon = medication.icon if medication else ICONES[0]
        self._color = medication.color if medication else CORES[0]
        
        borda = ft.OutlineInputBorder(border_radius=14, side=ft.BorderSide(2, T.INK))
        borda_style = {ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda}

        self.nome = ft.TextField(label="Nome do medicamento", value=nome_val, hint_text="Ex: Losartana", bgcolor=T.BRANCO, border=borda_style, text_size=14)
        self.dosagem = ft.TextField(label="Dosagem (opcional)", value=dosagem_val, hint_text="Ex: 50mg", bgcolor=T.BRANCO, border=borda_style, text_size=14)
        self.obs = ft.TextField(label="Observações (opcional)", hint_text="Ex: tomar com água", bgcolor=T.BRANCO, border=borda_style, text_size=14)
        
        self.hour_dd = ft.Dropdown(options=[ft.dropdown.Option(f"{i:02d}") for i in range(24)], value=h_val, bgcolor=T.BRANCO, border=borda_style, width=90)
        self.min_dd = ft.Dropdown(options=[ft.dropdown.Option(f"{i:02d}") for i in range(0, 60, 5)], value=m_val, bgcolor=T.BRANCO, border=borda_style, width=90)

        self.repeat_dd = ft.Dropdown(options=REPEAT_OPTIONS, value=repeat_val, bgcolor=T.BRANCO, border=borda_style)
        
        self._icon_row = ft.Row(wrap=True, spacing=8, run_spacing=8, alignment=ft.MainAxisAlignment.CENTER)
        self._color_row = ft.Row(wrap=True, spacing=8, run_spacing=8, alignment=ft.MainAxisAlignment.CENTER)

    def build(self) -> ft.Control:
        self._render_pickers()
        titulo = "Editar Remédio" if self.medication else "Novo Remédio"
        
        # Frasco centralizado
        imagem_topo = ft.Row([
            image("/images/frasco.svg", height=120)
        ], alignment=ft.MainAxisAlignment.CENTER) if not self.medication else ft.Container()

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
                ft.Row([self.hour_dd, txt(":", 20, bold=True), self.min_dd, self.repeat_dd], spacing=10),
                txt("Ícone e cor", 12, T.INK, bold=True),
                self._icon_row,
                self._color_row,
                self.obs,
                big_button("✓ Salvar Remédio", self._salvar, T.VERDE, T.BRANCO),
                big_button("Cancelar", lambda e: self.on_cancel(), T.BRANCO, T.INK), # <-- CANCELAR EMBAIXO DO SALVAR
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
        
        time_str = f"{self.hour_dd.value}:{self.min_dd.value}"
        
        med = Medication(
            id=self.medication.id if self.medication else 0,
            user_id=self.user_id,
            name=nome,
            dosage=(self.dosagem.value or "").strip() or None,
            time_str=time_str,
            repeat_days=self.repeat_dd.value,
            sound="default",
            icon=self._icon,
            color=self._color,
        )
        self.on_save(med)