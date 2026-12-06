from datetime import datetime, timedelta

from tomo.services.notification_actions import (
    ACTION_SNOOZE_5,
    ACTION_SNOOZE_10,
    ACTION_TAKEN,
    build_payload,
    next_snooze_at,
    parse_payload,
    snooze_minutes,
    snooze_notification_id,
)


def test_payload_roundtrip():
    at = datetime(2026, 12, 6, 8, 0)
    parsed = parse_payload(build_payload(7, at, snooze_count=2))
    assert parsed["med_id"] == 7
    assert parsed["scheduled_at"] == at
    assert parsed["snooze_count"] == 2


def test_payload_legado_so_com_med():
    parsed = parse_payload("med:3")
    assert parsed["med_id"] == 3
    assert parsed["scheduled_at"] is None
    assert parsed["snooze_count"] == 0


def test_payload_vazio_ou_invalido():
    assert parse_payload(None)["med_id"] is None
    assert parse_payload("lixo")["med_id"] is None
    assert parse_payload("med:abc;at:ontem")["med_id"] is None


def test_snooze_minutes():
    assert snooze_minutes(ACTION_SNOOZE_5) == 5
    assert snooze_minutes(ACTION_SNOOZE_10) == 10
    assert snooze_minutes(ACTION_TAKEN) is None
    assert snooze_minutes(None) is None


def test_snooze_id_e_horario():
    assert snooze_notification_id(4) == 4999
    now = datetime(2026, 12, 6, 8, 0)
    assert next_snooze_at(now, 10) == now + timedelta(minutes=10)
