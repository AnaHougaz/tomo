"""Modelo do usuário do Tomô?."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass
class User:
    id: int = 0
    name: str = ""
    birth_date: date | None = None
    avatar_path: str | None = None
    notifications_enabled: bool = True
    font_scale: float = 1.0
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def first_name(self) -> str:
        """Usado na saudação: 'Bom dia, Ana!' — só o primeiro nome."""
        return self.name.split()[0] if self.name else "você"