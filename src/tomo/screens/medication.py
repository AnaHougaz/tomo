"""Modelos de medicamento e confirmação de dose."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Medication:
    id: int = 0
    user_id: int = 0
    name: str = ""
    dosage: str | None = None
    time_str: str = "08:00"       # "HH:MM" - Horário de tomar
    repeat_days: str = "all"      # "all", "weekdays", "weekends", "none", "0", "1", ...
    sound: str = "default"        # default, alarm, notification, none
    color: str = "#A5D6A7"
    icon: str = "capsula"
    active: bool = True
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def display_name(self) -> str:
        return f"{self.name} · {self.dosage}" if self.dosage else self.name


@dataclass
class DoseConfirmation:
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