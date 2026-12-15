"""Lista de remédios, exames e consultas cadastrados."""
from __future__ import annotations

from datetime import date
from typing import Callable
import flet as ft

from tomo import theme as T
from tomo.components.ui import border, card, chip, med_icon, pad, routine_icon, txt
from tomo.models.medication import Medication
from tomo.models.routine import RoutineExam

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def texto_dias(valor: str) -> str:
    fixos = {"all": "Todo dia", "weekdays": "Dias úteis",
             "weekends": "Fim de semana", "none": "Só um dia"}
    if valor in fixos:
        return fixos[valor]
    return ", ".join(DIAS[int(d)] for d in valor.split(",") if d.isdigit() and int(d) < 7)


class MyMedicationsScreen:
    def __init__(
        self,
        meds: list[Medication],
        filtro_ativo: bool,
        on_new: Callable[[], None],
        on_edit: Callable[[Medication], None],
        on_delete: Callable[[Medication], None],
        on_toggle: Callable[[Medication], None],
        on_filter: Callable[[bool], None],
        routines: list[RoutineExam] | None = None,
        secao: str = "remedios",
        on_secao: Callable[[str], None] | None = None,
        on_complete_routine: Callable[[RoutineExam], None] | None = None,
        on_delete_routine: Callable[[RoutineExam], None] | None = None,
        on_new_routine: Callable[[], None] | None = None,
        on_edit_routine: Callable[[RoutineExam], None] | None = None,
    ) -> None:
        self.meds = meds
        self.filtro_ativo = filtro_ativo
        self.on_new = on_new
        self.on_edit = on_edit
        self.on_delete = on_delete
        self.on_toggle = on_toggle
        self.on_filter = on_filter
        self.routines = routines or []
        self.secao = secao
        self.on_secao = on_secao
        self.on_complete_routine = on_complete_routine
        self.on_delete_routine = on_delete_routine
        self.on_new_routine = on_new_routine
        self.on_edit_routine = on_edit_routine

    def build(self) -> ft.Control:
        titulo_pg = "Meus Remédios" if self.secao == "remedios" else "Exames e Consultas"
        acao_add = self.on_new if self.secao == "remedios" else (self.on_new_routine or self.on_new)

        header = ft.Row(
            [
                txt(titulo_pg, 26, titulo=True),
                ft.IconButton(
                    ft.Icons.ADD_CIRCLE,
                    icon_color=T.BRANCO,
                    bgcolor=T.VERDE,
                    icon_size=32,
                    on_click=lambda e: acao_add(),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        def sec_btn(key: str, label: str, ic: str):
            on = self.secao == key
            return ft.Container(
                content=ft.Row(
                    [
                        ft.Icon(ic, size=18, color=T.BRANCO if on else T.INK),
                        txt(label, 13, T.BRANCO if on else T.INK, bold=True),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=5,
                ),
                bgcolor=T.VERDE if on else None,
                border_radius=20,
                padding=ft.Padding(12, 8, 12, 8),
                expand=True,
                alignment=ft.Alignment(0, 0),
                on_click=lambda e, k=key: self.on_secao(k) if (self.on_secao and not on) else None,
            )

        secao_row = ft.Container(
            content=ft.Row(
                [
                    sec_btn("remedios", "Remédios", ft.Icons.MEDICATION_ROUNDED),
                    sec_btn("rotinas", "Exames e Consultas", ft.Icons.MEDICAL_SERVICES_ROUNDED),
                ],
                spacing=4,
            ),
            bgcolor=T.BRANCO,
            border_radius=24,
            padding=4,
            border=border(2, T.VERDE_CLARO),
        )

        itens: list[ft.Control] = [header, secao_row]

        if self.secao == "rotinas":
            hoje = date.today()
            ordenados = sorted(self.routines, key=lambda x: x.next_date)
            if not ordenados:
                itens.append(txt("Nenhum exame ou consulta agendado.", 14, T.CINZA, bold=True))
            else:
                for item in ordenados:
                    diff = (item.next_date - hoje).days
                    pode_concluir = diff <= 0
                    if diff < 0:
                        st_txt, st_cor = f"Atrasado ({abs(diff)}d)", T.VERMELHO
                    elif diff == 0:
                        st_txt, st_cor = "É HOJE!", T.VERDE
                    elif diff == 1:
                        st_txt, st_cor = "Amanhã", T.AMARELO
                    else:
                        st_txt, st_cor = f"Em {diff} dias", T.CEU

                    itens.append(
                        card(
                            ft.Column(
                                [
                                    ft.Row(
                                        [
                                            routine_icon(item, 50),
                                            ft.Column(
                                                [
                                                    txt(item.title, 16, T.INK, bold=True),
                                                    txt(f"{item.next_date:%d/%m/%Y} às {item.time_str}", 12, T.INK, bold=True),
                                                    txt(
                                                        f"{item.frequencia_texto}" + (f" · {item.location}" if item.location else ""),
                                                        11,
                                                        T.CINZA,
                                                    ),
                                                ],
                                                spacing=1,
                                                expand=True,
                                            ),
                                            chip(st_txt, st_cor, T.BRANCO if st_cor in (T.VERDE, T.VERMELHO) else T.INK),
                                        ],
                                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    ),
                                    ft.Row(
                                        [
                                            ft.Container(
                                                content=ft.Row(
                                                    [
                                                        ft.Icon(
                                                            ft.Icons.CHECK_CIRCLE_ROUNDED if pode_concluir else ft.Icons.EVENT_AVAILABLE_ROUNDED,
                                                            color=T.BRANCO if pode_concluir else T.CINZA,
                                                            size=18,
                                                        ),
                                                        txt(
                                                            "Fiz / Concluído!" if pode_concluir else f"Agendado para {item.next_date:%d/%m}",
                                                            13,
                                                            T.BRANCO if pode_concluir else T.CINZA,
                                                            bold=True,
                                                        ),
                                                    ],
                                                    alignment=ft.MainAxisAlignment.CENTER,
                                                    spacing=6,
                                                ),
                                                bgcolor=T.VERDE if pode_concluir else T.alpha(T.INK, 0.08),
                                                border_radius=14,
                                                border=border(2, T.INK if pode_concluir else T.CINZA),
                                                padding=pad(10, 8, 10, 8),
                                                expand=True,
                                                on_click=(
                                                    (lambda e, it=item: self.on_complete_routine(it))
                                                    if (pode_concluir and self.on_complete_routine)
                                                    else None
                                                ),
                                            ),
                                            ft.IconButton(
                                                ft.Icons.EDIT_OUTLINED,
                                                icon_color=T.INK,
                                                tooltip="Editar",
                                                on_click=lambda e, it=item: self.on_edit_routine(it) if self.on_edit_routine else None,
                                            ),
                                            ft.IconButton(
                                                ft.Icons.DELETE_OUTLINE_ROUNDED,
                                                icon_color=T.VERMELHO,
                                                tooltip="Remover",
                                                on_click=lambda e, it=item: self.on_delete_routine(it) if self.on_delete_routine else None,
                                            ),
                                        ],
                                        spacing=4,
                                    ),
                                ],
                                spacing=8,
                            ),
                            padding=12,
                            radius=20,
                        )
                    )
            return ft.Column(itens, spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)

        btn_ativos = ft.Container(
            content=txt("Ativos", 14, T.BRANCO if self.filtro_ativo else T.INK, bold=True),
            bgcolor=T.VERDE if self.filtro_ativo else None, border_radius=20,
            padding=ft.Padding(20, 8, 20, 8),
            on_click=lambda e: self.on_filter(True) if not self.filtro_ativo else None,
        )
        btn_pausados = ft.Container(
            content=txt("Pausados", 14, T.BRANCO if not self.filtro_ativo else T.INK, bold=True),
            bgcolor=T.VERDE if not self.filtro_ativo else None, border_radius=20,
            padding=ft.Padding(20, 8, 20, 8),
            on_click=lambda e: self.on_filter(False) if self.filtro_ativo else None,
        )
        toggle_row = ft.Container(
            content=ft.Row([btn_ativos, btn_pausados], spacing=10),
            bgcolor=T.BRANCO, border_radius=24, padding=4,
            border=border(2, T.VERDE_CLARO),
        )
        itens.append(toggle_row)

        meds_filtrados = [m for m in self.meds if m.active == self.filtro_ativo]

        if not meds_filtrados:
            itens.append(txt("Nenhum remédio aqui.", 14, T.CINZA, bold=True))
        else:
            for med in meds_filtrados:
                bg_color = T.VERDE_CLARO if med.color == T.VERDE else T.alpha(med.color, 0.3)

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
                                ft.Row([ft.Icon(ft.Icons.CALENDAR_TODAY, size=14, color=T.INK), txt(texto_dias(med.repeat_days), 12, T.INK, bold=True, expand=True)], spacing=4),
                            ], spacing=2, expand=True),
                            acoes,
                        ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        bgcolor=bg_color, border_radius=20, padding=12,
                        border=border(2, T.VERDE) if med.color == T.VERDE else border(1, T.CINZA),
                    )
                )

        return ft.Column(itens, spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
