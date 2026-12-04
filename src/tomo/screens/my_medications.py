"""Lista de remédios cadastrados."""
from __future__ import annotations

from typing import Callable
import flet as ft

from tomo import theme as T
from tomo.components.ui import big_button, card, med_icon, mascot, txt, border
from tomo.models.medication import Medication

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]  # 0 = segunda


def texto_dias(valor: str) -> str:
    fixos = {"all": "Todo dia", "weekdays": "Dias úteis",
             "weekends": "Fim de semana", "none": "Só um dia"}
    if valor in fixos:
        return fixos[valor]
    return ", ".join(DIAS[int(d)] for d in valor.split(",") if d.isdigit() and int(d) < 7)


class MyMedicationsScreen:
    def __init__(self, meds: list[Medication], filtro_ativo: bool,
                 on_new: Callable[[], None],
                 on_edit: Callable[[Medication], None],
                 on_delete: Callable[[Medication], None],
                 on_toggle: Callable[[Medication], None],
                 on_filter: Callable[[bool], None]) -> None:
        self.meds = meds
        self.filtro_ativo = filtro_ativo
        self.on_new = on_new
        self.on_edit = on_edit
        self.on_delete = on_delete
        self.on_toggle = on_toggle
        self.on_filter = on_filter

    def build(self) -> ft.Control:
        header = ft.Row([
            txt("Meus Remédios", 28, titulo=True),
            ft.IconButton(ft.Icons.ADD_CIRCLE, icon_color=T.BRANCO, bgcolor=T.VERDE, icon_size=32, on_click=lambda e: self.on_new())
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

        # Toggle Ativos/Pausados (Chama a função on_filter no app.py)
        btn_ativos = ft.Container(
            content=txt("Ativos", 14, T.BRANCO if self.filtro_ativo else T.INK, bold=True),
            bgcolor=T.VERDE if self.filtro_ativo else None, border_radius=20,
            padding=ft.Padding(20, 8, 20, 8),
            on_click=lambda e: self.on_filter(True) if not self.filtro_ativo else None
        )
        btn_pausados = ft.Container(
            content=txt("Pausados", 14, T.BRANCO if not self.filtro_ativo else T.INK, bold=True),
            bgcolor=T.VERDE if not self.filtro_ativo else None, border_radius=20,
            padding=ft.Padding(20, 8, 20, 8),
            on_click=lambda e: self.on_filter(False) if self.filtro_ativo else None
        )
        toggle_row = ft.Container(
            content=ft.Row([btn_ativos, btn_pausados], spacing=10),
            bgcolor=T.BRANCO, border_radius=24, padding=4,
            border=border(2, T.VERDE_CLARO)
        )

        meds_filtrados = [m for m in self.meds if m.active == self.filtro_ativo]

        itens = [header, toggle_row, ft.Container(height=10)]

        if not meds_filtrados:
            itens.append(txt("Nenhum remédio aqui.", 14, T.CINZA, bold=True))
        else:
            for med in meds_filtrados:
                bg_color = T.VERDE_CLARO if med.color == T.VERDE else T.alpha(med.color, 0.3)

                # Lado direito: pausar/retomar em cima, excluir e editar embaixo
                acoes = ft.Column([
                    ft.Switch(value=med.active, active_color=T.VERDE,
                              on_change=lambda e, m=med: self.on_toggle(m)),
                    ft.Row([
                        ft.IconButton(ft.Icons.DELETE_OUTLINE_ROUNDED, icon_color=T.VERMELHO,
                                      icon_size=22, tooltip="Remover",
                                      on_click=lambda e, m=med: self.on_delete(m)),
                        ft.IconButton(ft.Icons.CHEVRON_RIGHT, icon_color=T.INK, icon_size=22,
                                      tooltip="Editar",
                                      on_click=lambda e, m=med: self.on_edit(m)),
                    ], spacing=0, alignment=ft.MainAxisAlignment.END),
                ], spacing=0, horizontal_alignment=ft.CrossAxisAlignment.END)

                itens.append(
                    ft.Container(
                        content=ft.Row([
                            med_icon(med, 44),
                            ft.Column([
                                txt(med.name, 16, T.INK, bold=True),
                                txt(f"{med.dosage or '—'}", 12, T.CINZA),
                                ft.Row([ft.Icon(ft.Icons.ACCESS_TIME, size=14, color=T.INK), txt(med.time_str, 12, T.INK, bold=True)], spacing=4),
                                ft.Row([ft.Icon(ft.Icons.CALENDAR_TODAY, size=14, color=T.INK), txt(texto_dias(med.repeat_days), 12, T.INK, bold=True, expand=True)], spacing=4)
                            ], spacing=2, expand=True),
                            acoes,
                        ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        bgcolor=bg_color, border_radius=20, padding=12,
                        border=border(2, T.VERDE) if med.color == T.VERDE else border(1, T.CINZA)
                    )
                )

        return ft.Column(itens, spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)