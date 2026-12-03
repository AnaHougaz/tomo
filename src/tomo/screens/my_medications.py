"""Lista de remédios cadastrados + atalho para cadastrar."""
from __future__ import annotations

from typing import Callable

import flet as ft

from tomo import theme as T
from tomo.components.ui import big_button, card, med_icon, mascot, section_title, txt
from tomo.models.medication import Medication


def _repeat_label(repeat_days: str) -> str:
    mapa = {
        "all": "Todo dia", "weekdays": "Dias úteis", "weekends": "Fim de semana",
        "0": "Toda segunda", "1": "Toda terça", "2": "Toda quarta",
        "3": "Toda quinta", "4": "Toda sexta", "5": "Todo sábado",
        "6": "Todo domingo", "none": "Só hoje",
    }
    return mapa.get(repeat_days, repeat_days)


class MyMedicationsScreen:
    def __init__(self, meds: list[Medication],
                 on_new: Callable[[], None],
                 on_edit: Callable[[Medication], None],
                 on_delete: Callable[[Medication], None]) -> None:
        self.meds = meds
        self.on_new = on_new
        self.on_edit = on_edit
        self.on_delete = on_delete

    def build(self) -> ft.Control:
        header = ft.Row([
            txt("Meus remédios", 30, titulo=True),
            big_button("+ Novo", lambda e: self.on_new(), T.AMARELO, T.INK),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
           vertical_alignment=ft.CrossAxisAlignment.CENTER)

        if not self.meds:
            vazio = card(ft.Column([
                mascot("dorme", 130),
                txt("Nenhum remédio cadastrado ainda.", 16, bold=True),
                txt("Cadastra o primeiro pra começar.", 12, T.CINZA),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6),
                bg=T.CEU, radius=24)
            return ft.Column([header, vazio], spacing=14)

        itens = [section_title(f"{len(self.meds)} REMÉDIO(S)")]
        for med in self.meds:
            detalhes = f"{med.dosage or '—'} · {med.time_str} · {_repeat_label(med.repeat_days)}"
            itens.append(card(
                ft.Row([
                    med_icon(med, 52),
                    ft.Column([
                        txt(med.name, 16, bold=True),
                        txt(detalhes, 12, T.CINZA),
                    ], spacing=1, expand=True),
                    ft.IconButton(
                        ft.Icons.EDIT_ROUNDED,
                        icon_color=T.AZUL, icon_size=22,
                        on_click=lambda e, m=med: self.on_edit(m),
                    ),
                    ft.IconButton(
                        ft.Icons.DELETE_OUTLINE_ROUNDED,
                        icon_color=T.ROSA, icon_size=22,
                        on_click=lambda e, m=med: self.on_delete(m),
                    ),
                ], spacing=2, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                padding=12, radius=22,
            ))
        itens.append(ft.Container(height=8))
        return ft.Column([header, *itens], spacing=10)
