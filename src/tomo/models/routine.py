"""Modelo de exames de rotina e consultas médicas."""
from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta


def somar_meses(data_base: date, meses: int) -> date:
    mes = data_base.month - 1 + meses
    ano = data_base.year + mes // 12
    mes = mes % 12 + 1
    ultimo_dia = calendar.monthrange(ano, mes)[1]
    return date(ano, mes, min(data_base.day, ultimo_dia))


@dataclass
class RoutineExam:
    id: int = 0
    user_id: int = 0
    title: str = ""
    kind: str = "exame"             # "exame" | "consulta"
    location: str | None = None
    next_date: date = field(default_factory=date.today)
    time_str: str = "08:00"
    repeat_value: int = 0
    repeat_unit: str = "none"       # "none", "days", "weeks", "months"
    icon: str = "biotech"
    color: str = "#BBDEFB"
    active: bool = True
    completed_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def frequencia_texto(self) -> str:
        if self.repeat_unit == "none" or self.repeat_value <= 0:
            return "Só uma vez"
        if self.repeat_unit == "days":
            return "Todo dia" if self.repeat_value == 1 else f"A cada {self.repeat_value} dias"
        if self.repeat_unit == "weeks":
            return "A cada 1 semana" if self.repeat_value == 1 else f"A cada {self.repeat_value} semanas"
        if self.repeat_unit == "months":
            return "A cada 1 mês" if self.repeat_value == 1 else f"A cada {self.repeat_value} meses"
        return "Rotina"

    def proxima_data(self, a_partir_de: date | None = None) -> date | None:
        base = a_partir_de or date.today()
        if self.repeat_unit == "none" or self.repeat_value <= 0:
            return None
        if self.repeat_unit == "days":
            return base + timedelta(days=self.repeat_value)
        if self.repeat_unit == "weeks":
            return base + timedelta(weeks=self.repeat_value)
        if self.repeat_unit == "months":
            return somar_meses(base, self.repeat_value)
        return None


@dataclass
class RoutineCompletion:
    id: int = 0
    routine_id: int = 0
    scheduled_date: date = field(default_factory=date.today)
    completed_at: datetime = field(default_factory=datetime.now)
