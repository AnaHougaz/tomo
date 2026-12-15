"""Camada de persistência do Tomô? — SQLite puro, sem ORM."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Iterator

from tomo.models.medication import DoseConfirmation, Medication
from tomo.models.routine import RoutineCompletion, RoutineExam
from tomo.models.user import User


def resolve_db_path(filename: str = "tomo.db") -> Path:
    storage = os.getenv("FLET_APP_STORAGE_DATA")
    if storage:
        base = Path(storage)
        base.mkdir(parents=True, exist_ok=True)
        return base / filename
    return Path(filename)


SCHEMA_VERSION = 6

SCHEMA = """
CREATE TABLE IF NOT EXISTS user (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    birth_date TEXT,
    avatar_path TEXT,
    notifications_enabled INTEGER NOT NULL DEFAULT 1,
    font_scale REAL NOT NULL DEFAULT 1.0,
    track_meds INTEGER NOT NULL DEFAULT 1,
    track_water INTEGER NOT NULL DEFAULT 1,
    track_exercise INTEGER NOT NULL DEFAULT 0,
    track_exams INTEGER NOT NULL DEFAULT 1,
    water_goal_ml INTEGER NOT NULL DEFAULT 2000,
    exercise_time TEXT NOT NULL DEFAULT '18:00',
    xp INTEGER NOT NULL DEFAULT 0,
    gems INTEGER NOT NULL DEFAULT 50,
    streak_days INTEGER NOT NULL DEFAULT 0,
    last_active_date TEXT,
    daily_chest_claimed_date TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS medication (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    dosage TEXT,
    time_str TEXT NOT NULL DEFAULT '08:00',
    repeat_days TEXT NOT NULL DEFAULT 'all',
    sound TEXT NOT NULL DEFAULT 'default',
    color TEXT NOT NULL DEFAULT '#A5D6A7',
    icon TEXT NOT NULL DEFAULT 'capsula',
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dose_confirmation (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medication_id INTEGER NOT NULL REFERENCES medication(id) ON DELETE CASCADE,
    scheduled_at TEXT NOT NULL,
    confirmed_at TEXT,
    skipped_at TEXT,
    UNIQUE (medication_id, scheduled_at)
);

CREATE TABLE IF NOT EXISTS routine_exam (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'exame',
    location TEXT,
    next_date TEXT NOT NULL,
    time_str TEXT NOT NULL DEFAULT '08:00',
    repeat_value INTEGER NOT NULL DEFAULT 0,
    repeat_unit TEXT NOT NULL DEFAULT 'none',
    icon TEXT NOT NULL DEFAULT 'biotech',
    color TEXT NOT NULL DEFAULT '#BBDEFB',
    active INTEGER NOT NULL DEFAULT 1,
    completed_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS routine_completion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    routine_id INTEGER NOT NULL REFERENCES routine_exam(id) ON DELETE CASCADE,
    scheduled_date TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    UNIQUE (routine_id, scheduled_date)
);

CREATE TABLE IF NOT EXISTS reward_claim (
    claim_key TEXT PRIMARY KEY,
    claimed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS schema_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_dose_scheduled  ON dose_confirmation(scheduled_at);
CREATE INDEX IF NOT EXISTS idx_dose_medication ON dose_confirmation(medication_id);
CREATE INDEX IF NOT EXISTS idx_routine_next_date ON routine_exam(next_date);
CREATE INDEX IF NOT EXISTS idx_routine_comp_date ON routine_completion(scheduled_date);
"""


class Database:
    def __init__(self, path: str | Path | None = None) -> None:
        if path is None:
            path = resolve_db_path()
        self.path = str(path)
        self._ensure_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _ensure_schema(self) -> None:
        with self.connect() as conn:
            has_meta = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_meta'"
            ).fetchone()
            versao_atual = 0
            if has_meta:
                row = conn.execute("SELECT value FROM schema_meta WHERE key='version'").fetchone()
                if row:
                    try:
                        versao_atual = int(row["value"])
                    except Exception:
                        versao_atual = 0

            if versao_atual == 5:
                cols = {r["name"] for r in conn.execute("PRAGMA table_info(routine_exam)").fetchall()}
                if "icon" not in cols:
                    conn.execute("ALTER TABLE routine_exam ADD COLUMN icon TEXT NOT NULL DEFAULT 'biotech'")
                if "color" not in cols:
                    conn.execute("ALTER TABLE routine_exam ADD COLUMN color TEXT NOT NULL DEFAULT '#BBDEFB'")
            elif versao_atual != SCHEMA_VERSION:
                if versao_atual > 0:
                    print(f"[db] migrando schema v{versao_atual} -> v{SCHEMA_VERSION}")
                conn.executescript("""
                    DROP TABLE IF EXISTS reward_claim;
                    DROP TABLE IF EXISTS routine_completion;
                    DROP TABLE IF EXISTS routine_exam;
                    DROP TABLE IF EXISTS dose_confirmation;
                    DROP TABLE IF EXISTS medication;
                    DROP TABLE IF EXISTS user;
                    DROP TABLE IF EXISTS schema_meta;
                """)

            conn.executescript(SCHEMA)
            conn.execute(
                "INSERT OR REPLACE INTO schema_meta (key, value) VALUES ('version', ?)",
                (str(SCHEMA_VERSION),),
            )

    def claim_reward_once(self, key: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO reward_claim (claim_key, claimed_at) VALUES (?, ?)",
                (key, datetime.now().isoformat()),
            )
            return cur.rowcount > 0

    def get_user(self) -> User | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM user LIMIT 1").fetchone()
        return self._row_to_user(row) if row else None

    def create_user(self, user: User) -> User:
        with self.connect() as conn:
            cur = conn.execute(
                """INSERT INTO user (
                    name, birth_date, avatar_path, notifications_enabled, font_scale,
                    track_meds, track_water, track_exercise, track_exams,
                    water_goal_ml, exercise_time, xp, gems, streak_days,
                    last_active_date, daily_chest_claimed_date, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user.name,
                    user.birth_date.isoformat() if user.birth_date else None,
                    user.avatar_path,
                    int(user.notifications_enabled),
                    user.font_scale,
                    int(user.track_meds),
                    int(user.track_water),
                    int(user.track_exercise),
                    int(user.track_exams),
                    user.water_goal_ml,
                    user.exercise_time,
                    user.xp,
                    user.gems,
                    user.streak_days,
                    user.last_active_date.isoformat() if user.last_active_date else None,
                    user.daily_chest_claimed_date.isoformat() if user.daily_chest_claimed_date else None,
                    user.created_at.isoformat(),
                ),
            )
            user.id = cur.lastrowid
        return user

    def update_user(self, user: User) -> None:
        with self.connect() as conn:
            conn.execute(
                """UPDATE user SET
                    name = ?, birth_date = ?, avatar_path = ?,
                    notifications_enabled = ?, font_scale = ?,
                    track_meds = ?, track_water = ?, track_exercise = ?, track_exams = ?,
                    water_goal_ml = ?, exercise_time = ?,
                    xp = ?, gems = ?, streak_days = ?,
                    last_active_date = ?, daily_chest_claimed_date = ?
                   WHERE id = ?""",
                (
                    user.name,
                    user.birth_date.isoformat() if user.birth_date else None,
                    user.avatar_path,
                    int(user.notifications_enabled),
                    user.font_scale,
                    int(user.track_meds),
                    int(user.track_water),
                    int(user.track_exercise),
                    int(user.track_exams),
                    user.water_goal_ml,
                    user.exercise_time,
                    user.xp,
                    user.gems,
                    user.streak_days,
                    user.last_active_date.isoformat() if user.last_active_date else None,
                    user.daily_chest_claimed_date.isoformat() if user.daily_chest_claimed_date else None,
                    user.id,
                ),
            )

    def create_medication(self, med: Medication) -> Medication:
        with self.connect() as conn:
            cur = conn.execute(
                """INSERT INTO medication (user_id, name, dosage, time_str, repeat_days, sound, color, icon, active, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (med.user_id, med.name, med.dosage, med.time_str, med.repeat_days, med.sound, med.color, med.icon, int(med.active), med.created_at.isoformat()),
            )
            med.id = cur.lastrowid
        return med

    def list_medications(self, user_id: int, only_active: bool = True) -> list[Medication]:
        with self.connect() as conn:
            sql = "SELECT * FROM medication WHERE user_id = ?"
            params: list = [user_id]
            if only_active:
                sql += " AND active = 1"
            sql += " ORDER BY name COLLATE NOCASE"
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_medication(row) for row in rows]

    def update_medication(self, med: Medication) -> None:
        with self.connect() as conn:
            conn.execute(
                """UPDATE medication SET name = ?, dosage = ?, time_str = ?,
                   repeat_days = ?, sound = ?, color = ?, icon = ?, active = ?
                   WHERE id = ?""",
                (med.name, med.dosage, med.time_str, med.repeat_days,
                 med.sound, med.color, med.icon, int(med.active), med.id),
            )

    def delete_medication(self, med_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM medication WHERE id = ?", (med_id,))

    def confirm_dose(self, med_id: int, scheduled_at: datetime, confirmed_at: datetime | None = None) -> DoseConfirmation:
        confirmed_at = confirmed_at or datetime.now()
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO dose_confirmation (medication_id, scheduled_at, confirmed_at) VALUES (?, ?, ?)
                   ON CONFLICT (medication_id, scheduled_at) DO UPDATE SET confirmed_at = excluded.confirmed_at, skipped_at = NULL""",
                (med_id, scheduled_at.isoformat(), confirmed_at.isoformat()),
            )
            row = conn.execute(
                "SELECT * FROM dose_confirmation WHERE medication_id = ? AND scheduled_at = ?",
                (med_id, scheduled_at.isoformat()),
            ).fetchone()
        return self._row_to_confirmation(row)

    def skip_dose(self, med_id: int, scheduled_at: datetime, skipped_at: datetime | None = None) -> DoseConfirmation:
        skipped_at = skipped_at or datetime.now()
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO dose_confirmation (medication_id, scheduled_at, skipped_at) VALUES (?, ?, ?)
                   ON CONFLICT (medication_id, scheduled_at) DO UPDATE SET skipped_at = excluded.skipped_at, confirmed_at = NULL""",
                (med_id, scheduled_at.isoformat(), skipped_at.isoformat()),
            )
            row = conn.execute(
                "SELECT * FROM dose_confirmation WHERE medication_id = ? AND scheduled_at = ?",
                (med_id, scheduled_at.isoformat()),
            ).fetchone()
        return self._row_to_confirmation(row)

    def undo_confirmation(self, med_id: int, scheduled_at: datetime) -> None:
        with self.connect() as conn:
            conn.execute(
                "DELETE FROM dose_confirmation WHERE medication_id = ? AND scheduled_at = ?",
                (med_id, scheduled_at.isoformat()),
            )

    def list_confirmations_between(self, user_id: int, start: datetime, end: datetime) -> list[DoseConfirmation]:
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT dc.* FROM dose_confirmation dc
                   JOIN medication m ON m.id = dc.medication_id
                   WHERE m.user_id = ? AND dc.scheduled_at BETWEEN ? AND ?
                   ORDER BY dc.scheduled_at""",
                (user_id, start.isoformat(), end.isoformat()),
            ).fetchall()
        return [self._row_to_confirmation(r) for r in rows]

    def count_confirmed_doses(self, user_id: int) -> int:
        with self.connect() as conn:
            row = conn.execute(
                """SELECT COUNT(*) AS c FROM dose_confirmation dc
                   JOIN medication m ON m.id = dc.medication_id
                   WHERE m.user_id = ? AND dc.confirmed_at IS NOT NULL""",
                (user_id,),
            ).fetchone()
        return int(row["c"]) if row else 0

    def create_routine(self, item: RoutineExam) -> RoutineExam:
        with self.connect() as conn:
            cur = conn.execute(
                """INSERT INTO routine_exam (
                    user_id, title, kind, location, next_date, time_str,
                    repeat_value, repeat_unit, icon, color, active, completed_count, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    item.user_id,
                    item.title,
                    item.kind,
                    item.location,
                    item.next_date.isoformat(),
                    item.time_str,
                    item.repeat_value,
                    item.repeat_unit,
                    item.icon,
                    item.color,
                    int(item.active),
                    item.completed_count,
                    item.created_at.isoformat(),
                ),
            )
            item.id = cur.lastrowid
        return item

    def list_routines(self, user_id: int, only_active: bool = True) -> list[RoutineExam]:
        with self.connect() as conn:
            sql = "SELECT * FROM routine_exam WHERE user_id = ?"
            params: list = [user_id]
            if only_active:
                sql += " AND active = 1"
            sql += " ORDER BY next_date ASC, time_str ASC"
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_routine(r) for r in rows]

    def update_routine(self, item: RoutineExam) -> None:
        with self.connect() as conn:
            conn.execute(
                """UPDATE routine_exam SET
                    title = ?, kind = ?, location = ?, next_date = ?, time_str = ?,
                    repeat_value = ?, repeat_unit = ?, icon = ?, color = ?, active = ?, completed_count = ?
                   WHERE id = ?""",
                (
                    item.title,
                    item.kind,
                    item.location,
                    item.next_date.isoformat(),
                    item.time_str,
                    item.repeat_value,
                    item.repeat_unit,
                    item.icon,
                    item.color,
                    int(item.active),
                    item.completed_count,
                    item.id,
                ),
            )

    def delete_routine(self, item_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM routine_exam WHERE id = ?", (item_id,))

    def record_routine_completion(self, routine_id: int, scheduled_date: date) -> None:
        with self.connect() as conn:
            conn.execute(
                """INSERT OR IGNORE INTO routine_completion (routine_id, scheduled_date, completed_at)
                   VALUES (?, ?, ?)""",
                (routine_id, scheduled_date.isoformat(), datetime.now().isoformat()),
            )

    def list_routine_completions_between(self, user_id: int, start: date, end: date) -> list[RoutineCompletion]:
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT rc.* FROM routine_completion rc
                   JOIN routine_exam r ON r.id = rc.routine_id
                   WHERE r.user_id = ? AND rc.scheduled_date BETWEEN ? AND ?
                   ORDER BY rc.scheduled_date""",
                (user_id, start.isoformat(), end.isoformat()),
            ).fetchall()
        return [
            RoutineCompletion(
                id=r["id"],
                routine_id=r["routine_id"],
                scheduled_date=datetime.fromisoformat(r["scheduled_date"]).date(),
                completed_at=datetime.fromisoformat(r["completed_at"]),
            )
            for r in rows
        ]

    def count_completed_routines(self, user_id: int) -> int:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(SUM(completed_count), 0) AS c FROM routine_exam WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return int(row["c"]) if row else 0

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            name=row["name"],
            birth_date=datetime.fromisoformat(row["birth_date"]).date() if row["birth_date"] else None,
            avatar_path=row["avatar_path"],
            notifications_enabled=bool(row["notifications_enabled"]),
            font_scale=row["font_scale"],
            track_meds=bool(row["track_meds"]),
            track_water=bool(row["track_water"]),
            track_exercise=bool(row["track_exercise"]),
            track_exams=bool(row["track_exams"]),
            water_goal_ml=row["water_goal_ml"],
            exercise_time=row["exercise_time"],
            xp=row["xp"],
            gems=row["gems"],
            streak_days=row["streak_days"],
            last_active_date=datetime.fromisoformat(row["last_active_date"]).date() if row["last_active_date"] else None,
            daily_chest_claimed_date=datetime.fromisoformat(row["daily_chest_claimed_date"]).date() if row["daily_chest_claimed_date"] else None,
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    @staticmethod
    def _row_to_medication(row: sqlite3.Row) -> Medication:
        return Medication(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            dosage=row["dosage"],
            time_str=row["time_str"],
            repeat_days=row["repeat_days"],
            sound=row["sound"],
            color=row["color"],
            icon=row["icon"],
            active=bool(row["active"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    @staticmethod
    def _row_to_confirmation(row: sqlite3.Row) -> DoseConfirmation:
        return DoseConfirmation(
            id=row["id"],
            medication_id=row["medication_id"],
            scheduled_at=datetime.fromisoformat(row["scheduled_at"]),
            confirmed_at=datetime.fromisoformat(row["confirmed_at"]) if row["confirmed_at"] else None,
            skipped_at=datetime.fromisoformat(row["skipped_at"]) if row["skipped_at"] else None,
        )

    @staticmethod
    def _row_to_routine(row: sqlite3.Row) -> RoutineExam:
        keys = row.keys()
        return RoutineExam(
            id=row["id"],
            user_id=row["user_id"],
            title=row["title"],
            kind=row["kind"],
            location=row["location"],
            next_date=datetime.fromisoformat(row["next_date"]).date(),
            time_str=row["time_str"],
            repeat_value=row["repeat_value"],
            repeat_unit=row["repeat_unit"],
            icon=row["icon"] if "icon" in keys and row["icon"] else ("biotech" if row["kind"] == "exame" else "medico"),
            color=row["color"] if "color" in keys and row["color"] else "#BBDEFB",
            active=bool(row["active"]),
            completed_count=row["completed_count"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
