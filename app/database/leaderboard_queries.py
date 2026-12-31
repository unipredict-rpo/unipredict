"""Poizvedbe za lestvici študentov in fakultet."""

from app.database import db
from app.models import (
    VLOGA_STUDENT,
    Event,
    Faculty,
    Prediction,
    User,
)


def list_students_for_leaderboard():
    """Vrne študente skupaj s podatki o njihovih fakultetah."""
    poizvedba = (
        db.select(
            User.id,
            User.username,
            User.faculty_id,
            Faculty.name,
            Faculty.short_name,
        )
        .outerjoin(
            Faculty, User.faculty_id == Faculty.id
        )
        .where(User.role == VLOGA_STUDENT)
        .order_by(User.id)
    )

    return db.session.execute(poizvedba).all()


def list_predictions_for_leaderboard(od, do):
    """Vrne napovedi študentov za dogodke z rokom v obdobju."""
    poizvedba = (
        db.select(
            Prediction.user_id,
            Prediction.answer,
            Prediction.stake,
            Event.status,
            Event.result,
        )
        .join(Event, Prediction.event_id == Event.id)
        .join(User, Prediction.user_id == User.id)
        .where(
            User.role == VLOGA_STUDENT,
            Event.deadline >= od,
            Event.deadline < do,
        )
    )

    return db.session.execute(poizvedba).all()