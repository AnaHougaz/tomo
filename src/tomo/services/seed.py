"""Sem dados de exemplo por padrão.

Se quiser rodar em modo demo, defina a env var TOMO_DEMO=1 antes de abrir o app
(os dados são criados só se o banco estiver vazio).
"""
from __future__ import annotations

import random
from datetime import date, datetime, timedelta

from tomo import theme as T
from tomo.models.medication import Medication
from tomo.models.user import User
from tomo.services.database import Database
from tomo.services.schedule import doses_for_date

DEMO_HISTORY_DAYS = 24


def seed_demo_data(db: Database) -> User:
    """Só para desenvolvimento — cria usuária 'Ana' + 3 remédios + histórico."""
    created = datetime.now() - timedelta(days=DEMO_HISTORY_DAYS)
    user = db.create_user(User(name="Ana",
                               avatar_path="/images/avatars/avatar_1.svg",
                               created_at=created))
    meds = [
        Medication(user_id=user.id, name="Losartana", dosage="50mg",
                   times=["08:00"], icon="redondo", color=T.VERDE),
        Medication(user_id=user.id, name="Metformina", dosage="500mg",
                   times=["08:00", "20:00"], icon="capsula", color=T.LARANJA),
        Medication(user_id=user.id, name="Vitamina D", dosage="2000 UI",
                   times=["14:00"], icon="sol", color=T.AMARELO),
    ]
    for m in meds:
        db.create_medication(m)

    today = date.today()
    for back in range(DEMO_HISTORY_DAYS, 0, -1):
        day = today - timedelta(days=back)
        rng = random.Random(day.toordinal())
        for med, sched in doses_for_date(meds, day):
            roll = rng.random()
            if roll < 0.78:
                db.confirm_dose(med.id, sched,
                                sched + timedelta(minutes=rng.randint(1, 25)))
            elif roll < 0.88:
                db.skip_dose(med.id, sched, sched + timedelta(minutes=30))
    return user