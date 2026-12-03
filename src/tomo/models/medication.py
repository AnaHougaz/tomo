"""Modelos de medicamento e confirmação de dose."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Medication:
    id: int = 0
    user_id: int = 0
    name: str = ""
    dosage: str | None = None            # "50mg"
    notes: str | None = None             # "tomar com água"
    color: str = "#A5D6A7"               # cor do card
    icon: str = "💊"                     # emoji ou ícone
    times: list[str] = field(default_factory=list)  # ["08:00", "20:00"]
    active: bool = True
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def display_name(self) -> str:
        if self.dosage:
            return f"{self.name} · {self.dosage}"
        return self.name


@dataclass
class DoseConfirmation:
    """Registro de uma dose agendada — confirmada, pulada ou pendente.

    A distinção é intencional:
    - `confirmed_at` preenchido  → pessoa confirmou que tomou
    - `skipped_at` preenchido    → pessoa disse que pulou
    - ambos vazios               → ainda não houve registro (NÃO é "não tomou")
    """
    id: int = 0
    medication_id: int = 0
    scheduled_at: datetime = field(default_factory=datetime.now)
    confirmed_at: datetime | None = None
    skipped_at: datetime | None = None

    @property
    def status(self) -> str:
        if self.confirmed_at is not None:
            return "confirmed"
        if self.skipped_at is not None:
            return "skipped"
        return "pending"