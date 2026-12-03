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

def day_statuses(
    medications: list[Medication],
    confirmations: list[DoseConfirmation],
    days: list[date],
    now: datetime | None = None,
    since: date | None = None,
) -> dict[date, str]:
    """Status de cada dia, para pintar semana/calendário.

    none    → sem doses (ou antes de o app existir)
    full    → tomou tudo
    partial → tomou parte
    missed  → dia passado (ou hora já passou hoje) sem nenhuma dose tomada
    pending → hoje, ainda há doses a vir e nenhuma tomada
    future  → dia que ainda não chegou
    """
    now = now or datetime.now()
    by_key = {(c.medication_id, c.scheduled_at): c for c in confirmations}
    out: dict[date, str] = {}
    for d in days:
        doses = doses_for_date(medications, d)
        if not doses or (since is not None and d < since):
            out[d] = "none"
            continue
        done = sum(1 for m, s in doses
                   if (c := by_key.get((m.id, s))) and c.status == "confirmed")
        if done == len(doses):
            out[d] = "full"
        elif d > now.date():
            out[d] = "future"
        elif done > 0:
            out[d] = "partial"
        elif d == now.date() and any(s > now for _, s in doses):
            out[d] = "pending"
        else:
            out[d] = "missed"
    return out


def current_streak(statuses: dict[date, str], today: date) -> int:
    """Dias seguidos com tudo tomado, contando de hoje para trás.

    Hoje ainda incompleto não quebra a sequência (a pessoa ainda tem o dia).
    """
    streak = 0
    d = today
    if statuses.get(d) in ("partial", "pending", "none", "future"):
        d -= timedelta(days=1)
    while statuses.get(d) == "full":
        streak += 1
        d -= timedelta(days=1)
    return streak