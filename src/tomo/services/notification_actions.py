"""Ações de notificação (adiar/tomei) — lógica pura, sem depender do Flet.

O payload carrega o medicamento, o horário original da dose e quantas vezes
ela já foi adiada. Assim, quando a pessoa toca em "Adiar" na tela bloqueada,
o app sabe exatamente qual dose reagendar — e o botão "Tomei" confirma a
dose certa, mesmo depois de vários adiamentos.
"""
from __future__ import annotations

from datetime import datetime, timedelta

ACTION_SNOOZE_5 = "snooze_5"
ACTION_SNOOZE_10 = "snooze_10"
ACTION_TAKEN = "taken"

SNOOZE_MINUTES = {
    ACTION_SNOOZE_5: 5,
    ACTION_SNOOZE_10: 10,
}

# Slot fixo do lembrete adiado dentro do bloco de IDs de cada medicamento
# (IDs regulares usam med.id * 1000 + 0..9).
SNOOZE_ID_OFFSET = 999


def build_payload(med_id: int, scheduled_at: datetime, snooze_count: int = 0) -> str:
    return f"med:{med_id};at:{scheduled_at.isoformat()};snooze:{snooze_count}"


def parse_payload(payload: str | None) -> dict:
    """Lê o payload da notificação. Aceita também o formato antigo 'med:<id>'."""
    result: dict = {"med_id": None, "scheduled_at": None, "snooze_count": 0}
    if not payload:
        return result
    for part in payload.split(";"):
        key, _, value = part.partition(":")
        if key == "med":
            try:
                result["med_id"] = int(value)
            except ValueError:
                pass
        elif key == "at":
            try:
                result["scheduled_at"] = datetime.fromisoformat(value)
            except ValueError:
                pass
        elif key == "snooze":
            try:
                result["snooze_count"] = int(value)
            except ValueError:
                pass
    return result


def snooze_minutes(action_id: str | None) -> int | None:
    """Minutos de adiamento da ação, ou None se a ação não for de adiar."""
    return SNOOZE_MINUTES.get(action_id or "")


def snooze_notification_id(med_id: int) -> int:
    return med_id * 1000 + SNOOZE_ID_OFFSET


def next_snooze_at(now: datetime, minutes: int) -> datetime:
    return now + timedelta(minutes=minutes)
