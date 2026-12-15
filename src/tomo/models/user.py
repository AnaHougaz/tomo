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
    # Preferências do que monitorar
    track_meds: bool = True
    track_water: bool = True
    track_exercise: bool = False
    track_exams: bool = False
    water_goal_ml: int = 2000
    exercise_time: str = "18:00"
    # Gamificação estilo Duolingo
    xp: int = 0
    gems: int = 50
    streak_days: int = 0
    last_active_date: date | None = None
    daily_chest_claimed_date: date | None = None
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def first_name(self) -> str:
        """Usado na saudação: 'Bom dia, Ana!' — só o primeiro nome."""
        return self.name.split()[0] if self.name else "você"

    @property
    def level(self) -> int:
        return (self.xp // 100) + 1

    @property
    def level_progress(self) -> float:
        return (self.xp % 100) / 100.0

    @property
    def level_title(self) -> str:
        titulos = [
            "Liga Bronze",
            "Liga Prata",
            "Liga Ouro",
            "Liga Safira",
            "Liga Rubi",
            "Liga Esmeralda",
            "Liga Diamante",
        ]
        return titulos[min(self.level - 1, len(titulos) - 1)]