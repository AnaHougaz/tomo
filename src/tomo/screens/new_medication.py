"""Formulário de cadastro de remédio."""
from __future__ import annotations

import re
from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.components.ui import big_button, border, card, image, txt
from tomo.models.medication import Medication

ICONES = ["capsula", "redondo", "gotas", "sol", "lua", "xarope", "coracao", "folha"]
CORES = [T.VERDE, T.LARANJA, T.AMARELO, T.AZUL, T.ROSA, T.ROXO, T.VERDE_ESC]


def _parse_times(raw: str) -> list[str] | None:
    """Aceita '08:00, 20:00', '10:00 22:00' ou '08:00; 20:00'."""
    if not raw:
        return None
    
    # A MÁGICA ESTÁ AQUI: o re.split quebra a string em qualquer coisa que não seja número ou ':'
    # Exemplo: "10:00 22:00" vira ["10:00", "22:00"]
    parts = re.split(r'[^\d:]+', raw.strip())
    
    out: list[str] = []
    for p in parts:
        if not p:
            continue
        try:
            h, m = p.split(":")
            h, m = int(h), int(m)
            if not (0 <= h <= 23 and 0 <= m <= 59):
                return None
            out.append(f"{h:02d}:{m:02d}")
        except Exception:
            return None
            
    return sorted(list(set(out))) if out else None


class NewMedicationScreen:
    def __init__(self, user_id: int,
                 on_save: Callable[[Medication], None],
                 on_cancel: Callable[[], None]) -> None:
        self.user_id = user_id
        self.on_save = on_save
        self.on_cancel = on_cancel

        # Configuração das bordas no padrão do Flet 1.x (sem deprecation warnings)
        borda = ft.OutlineInputBorder(border_radius=18, side=ft.BorderSide(2.5, T.INK))
        borda_focus = ft.OutlineInputBorder(border_radius=18, side=ft.BorderSide(2.5, T.AZUL))

        self.nome = ft.TextField(
            label="Nome do remédio *", hint_text="ex: Losartana", bgcolor=T.BRANCO,
            border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus}
        )
        self.dosagem = ft.TextField(
            label="Dosagem (opcional)", hint_text="ex: 50mg", bgcolor=T.BRANCO,
            border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus}
        )
        self.horarios = ft.TextField(
            label="Horários *", hint_text="ex: 08:00, 20:00", bgcolor=T.BRANCO,
            border={ft.ControlState.DEFAULT: borda, ft.ControlState.FOCUSED: borda_focus}
        )
        
        self._icon = ICONES[0]
        self._color = CORES[0]
        self._icon_row = ft.Row(wrap=True, spacing=8, run_spacing=8,
                                alignment=ft.MainAxisAlignment.CENTER)
        self._color_row = ft.Row(wrap=True, spacing=8, run_spacing=8,
                                 alignment=ft.MainAxisAlignment.CENTER)

    def build(self) -> ft.Control:
        self._render_pickers()
        return ft.Column(
            [
                ft.Row([
                    txt("Novo remédio", 28, titulo=True),
                    ft.IconButton(ft.Icons.CLOSE_ROUNDED, icon_color=T.INK,
                                  on_click=lambda e: self.on_cancel()),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                card(ft.Column([self.nome, self.dosagem, self.horarios], spacing=12)),
                txt("Tipo", 13, T.CINZA, bold=True),
                card(self._icon_row, padding=10),
                txt("Cor", 13, T.CINZA, bold=True),
                card(self._color_row, padding=12),
                big_button("Salvar remédio", self._salvar, T.VERDE, T.BRANCO,
                           ft.Icons.CHECK_ROUNDED),
                big_button("Cancelar", lambda e: self.on_cancel(), T.BRANCO, T.INK),
                ft.Container(height=8),
            ],
            spacing=12,
        )

    def _render_pickers(self) -> None:
        self._icon_row.controls = [
            ft.Container(
                content=image(f"/icons/{k}.svg", 32, 32),
                width=52, height=52, border_radius=14,
                bgcolor=T.alpha(self._color, 0.35) if k == self._icon else T.BRANCO,
                border=border(2.5, T.INK) if k == self._icon else border(2, T.CINZA),
                alignment=ft.Alignment(0, 0),
                on_click=lambda e, key=k: self._set_icon(key),
            ) for k in ICONES
        ]
        self._color_row.controls = [
            ft.Container(
                width=40, height=40, bgcolor=c, border_radius=20,
                border=border(4, T.INK) if c == self._color else border(2, T.CINZA),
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
        # 1. Verifica o nome
        nome = (self.nome.value or "").strip()
        if not nome:
            self.nome.error_text = "O nome é obrigatório."
            self.nome.update()
            return
            
        # 2. Verifica os horários
        times = _parse_times(self.horarios.value or "")
        if not times:
            self.horarios.error_text = "Formato inválido. Use ex: 08:00, 20:00"
            self.horarios.update()
            return
            
        # 3. Limpa os erros antigos e envia para o app.py
        self.nome.error_text = None
        self.horarios.error_text = None
        self.nome.update()
        self.horarios.update()
        
        med = Medication(
            user_id=self.user_id,
            name=nome,
            dosage=(self.dosagem.value or "").strip() or None,
            icon=self._icon,
            color=self._color,
            times=times,
        )
        self.on_save(med)