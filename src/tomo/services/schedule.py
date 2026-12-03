"""Cálculo de doses esperadas por dia."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from tomo.models.medication import DoseConfirmation, Medication


def doses_for_date(
    medications: list[Medication], day: date
) -> list[tuple[Medication, datetime]]:
    """Retorna (medicamento, horário agendado) de todos os remédios ativos no dia."""
    result: list[tuple[Medication, datetime]] = []
    for med in medications:
        if not med.active:
            continue
        for t_str in med.times:
            h, m = map(int, t_str.split(":"))
            result.append((med, datetime.combine(day, time(hour=h, minute=m))))
    result.sort(key=lambda item: item[1])
    return result


def day_summary(
    medications: list[Medication],
    confirmations: list[DoseConfirmation],
    day: date,
) -> dict:
    """Resumo do dia para a tela Início: total, confirmados, pendentes."""
    expected = doses_for_date(medications, day)
    by_key = {(c.medication_id, c.scheduled_at): c for c in confirmations}

    confirmed = pending = skipped = 0
    for med, scheduled in expected:
        conf = by_key.get((med.id, scheduled))
        status = conf.status if conf else "pending"
        if status == "confirmed":
            confirmed += 1
        elif status == "skipped":
            skipped += 1
        else:
            pending += 1

    return {
        "total": len(expected),
        "confirmed": confirmed,
        "pending": pending,
        "skipped": skipped,
        "progress": confirmed / len(expected) if expected else 0.0,
    }

def doses_between(
    medications: list[Medication], start: datetime, end: datetime
) -> list[tuple[Medication, datetime]]:
    """Todas as doses esperadas entre `start` e `end` (inclusive, por dia)."""
    result: list[tuple[Medication, datetime]] = []
    current = start.date()
    end_day = end.date()
    while current <= end_day:
        for med, sched in doses_for_date(medications, current):
            if start <= sched <= end:
                result.append((med, sched))
        current += timedelta(days=1)
    return result