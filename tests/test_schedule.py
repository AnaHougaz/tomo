from datetime import date, datetime, timedelta

from tomo.models.medication import Medication
from tomo.models.user import User
from tomo.services.database import Database
from tomo.services.schedule import current_streak, day_statuses, doses_for_date


def _setup(tmp_path):
    db = Database(tmp_path / "t.db")
    u = db.create_user(User(name="Ana"))
    m = db.create_medication(Medication(user_id=u.id, name="X", times=["08:00", "20:00"]))
    return db, u, m


def test_day_statuses_and_streak(tmp_path):
    db, u, m = _setup(tmp_path)
    today = date(2026, 12, 3)
    now = datetime(2026, 12, 3, 12, 0)
    meds = db.list_medications(u.id)
    # ontem: tudo; anteontem: só uma; hoje: manhã tomada
    for back, qtd in ((1, 2), (2, 1), (0, 1)):
        for _, s in doses_for_date(meds, today - timedelta(days=back))[:qtd]:
            db.confirm_dose(m.id, s)
    days = [today - timedelta(days=i) for i in range(4, -2, -1)]
    confs = db.list_confirmations_between(u.id, datetime(2026, 11, 29), datetime(2026, 12, 5))
    st = day_statuses(meds, confs, days, now=now)
    assert st[today - timedelta(days=1)] == "full"
    assert st[today - timedelta(days=2)] == "partial"
    assert st[today - timedelta(days=3)] == "missed"
    assert st[today] == "partial"
    assert st[today + timedelta(days=1)] == "future"
    assert current_streak(st, today) == 1


def test_since_ignores_days_before_install(tmp_path):
    db, u, _ = _setup(tmp_path)
    meds = db.list_medications(u.id)
    d = date(2026, 12, 1)
    st = day_statuses(meds, [], [d], now=datetime(2026, 12, 3), since=date(2026, 12, 2))
    assert st[d] == "none"