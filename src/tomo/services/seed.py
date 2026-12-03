"""Dados de exemplo para desenvolvimento. Nunca roda em produção."""
from __future__ import annotations

from tomo.models.medication import Medication
from tomo.models.user import User
from tomo.services.database import Database


def seed_if_empty(db: Database) -> User:
    """Cria a Ana + 3 medicamentos se o banco estiver vazio."""
    user = db.get_user()
    if user is not None:
        return user

    user = db.create_user(User(name="Ana"))

    for med in [
        Medication(user_id=user.id, name="Losartana", dosage="50mg",
                   times=["08:00"], icon="💊", color="#A5D6A7"),
        Medication(user_id=user.id, name="Metformina", dosage="500mg",
                   times=["08:00", "20:00"], icon="💊", color="#FFCC80"),
        Medication(user_id=user.id, name="Vitamina D", dosage="2000 UI",
                   times=["14:00"], icon="🌞", color="#FFF59D"),
    ]:
        db.create_medication(med)

    return user