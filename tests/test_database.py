from datetime import date, datetime

import pytest

from tomo.models.medication import Medication
from tomo.models.user import User
from tomo.services.database import Database
from tomo.services.schedule import day_summary, doses_for_date


@pytest.fixture
def db(tmp_path):
    return Database(tmp_path / "test.db")


def test_create_and_load_user(db):
    user = db.create_user(User(name="Ana"))
    assert user.id > 0
    loaded = db.get_user()
    assert loaded is not None
    assert loaded.name == "Ana"


def test_medication_times_roundtrip(db):
    user = db.create_user(User(name="Ana"))
    db.create_medication(
        Medication(user_id=user.id, name="Losartana", dosage="50mg",
                   times=["08:00", "20:00"])
    )
    meds = db.list_medications(user.id)
    assert len(meds) == 1
    assert meds[0].times == ["08:00", "20:00"]


def test_confirm_dose_persists(db):
    user = db.create_user(User(name="Ana"))
    med = db.create_medication(
        Medication(user_id=user.id, name="X", times=["08:00"])
    )
    sched = datetime(2026, 12, 3, 8, 0)
    conf = db.confirm_dose(med.id, sched)
    assert conf.status == "confirmed"
    again = db.get_confirmation(med.id, sched)
    assert again is not None
    assert again.status == "confirmed"


def test_undo_confirmation(db):
    user = db.create_user(User(name="Ana"))
    med = db.create_medication(
        Medication(user_id=user.id, name="X", times=["08:00"])
    )
    sched = datetime(2026, 12, 3, 8, 0)
    db.confirm_dose(med.id, sched)
    db.undo_confirmation(med.id, sched)
    assert db.get_confirmation(med.id, sched) is None


def test_day_summary(db):
    user = db.create_user(User(name="Ana"))
    med = db.create_medication(
        Medication(user_id=user.id, name="X", times=["08:00", "20:00"])
    )
    today = date(2026, 12, 3)
    meds = db.list_medications(user.id)
    doses = doses_for_date(meds, today)
    assert len(doses) == 2

    db.confirm_dose(med.id, doses[0][1])
    confs = [
        db.get_confirmation(med.id, doses[0][1]),
        db.get_confirmation(med.id, doses[1][1]),
    ]
    confs = [c for c in confs if c is not None]
    summary = day_summary(meds, confs, today)
    assert summary["confirmed"] == 1
    assert summary["pending"] == 1
    assert summary["progress"] == 0.5