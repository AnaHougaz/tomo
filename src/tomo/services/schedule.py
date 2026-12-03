"""Cálculo de doses esperadas por dia."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from tomo.models.medication import DoseConfirmation, Medication


def doses_for_date(medications: list[Medication], day: date) -> list[tuple[Medication, datetime]]:
    result: list[tuple[Medication, datetime]] = []
    for med in medications:
        if not med.active: continue
        
        # Verifica se o remédio deve ser tomado neste dia da semana
        if med.repeat_days == "none":
            if day != med.created_at.date(): continue
        elif med.repeat_days == "weekdays":
            if day.weekday() >= 5: continue
        elif med.repeat_days == "weekends":
            if day.weekday() < 5: continue
        elif med.repeat_days != "all":
            days = med.repeat_days.split(",")
            if str(day.weekday()) not in days: continue

        try:
            h, m = map(int, med.time_str.split(":"))
            sched = datetime.combine(day, time(h, m))
            result.append((med, sched))
        except Exception:
            continue
            
    result.sort(key=lambda item: item[1])
    return result


def day_summary(medications: list[Medication], confirmations: list[DoseConfirmation], day: date) -> dict:
    expected = doses_for_date(medications, day)
    by_key = {(c.medication_id, c.scheduled_at): c for c in confirmations}
    confirmed = pending = skipped = 0
    for med, scheduled in expected:
        conf = by_key.get((med.id, scheduled))
        status = conf.status if conf else "pending"
        if status == "confirmed": confirmed += 1
        elif status == "skipped": skipped += 1
        else: pending += 1
    return {
        "total": len(expected), "confirmed": confirmed, "pending": pending,
        "skipped": skipped, "progress": confirmed / len(expected) if expected else 0.0,
    }


def day_statuses(medications: list[Medication], confirmations: list[DoseConfirmation], days: list[date], now: datetime | None = None, since: date | None = None) -> dict[date, str]:
    now = now or datetime.now()
    by_key = {(c.medication_id, c.scheduled_at): c for c in confirmations}
    out: dict[date, str] = {}
    for d in days:
        doses = doses_for_date(medications, d)
        if not doses or (since is not None and d < since):
            out[d] = "none"
            continue
        done = sum(1 for m, s in doses if (c := by_key.get((m.id, s))) and c.status == "confirmed")
        if done == len(doses): out[d] = "full"
        elif d > now.date(): out[d] = "future"
        elif done > 0: out[d] = "partial"
        elif d == now.date() and any(s > now for _, s in doses): out[d] = "pending"
        else: out[d] = "missed"
    return out


def current_streak(statuses: dict[date, str], today: date) -> int:
    streak = 0
    d = today
    if statuses.get(d) in ("partial", "pending", "none", "future"):
        d -= timedelta(days=1)
    while statuses.get(d) == "full":
        streak += 1
        d -= timedelta(days=1)
    return streak