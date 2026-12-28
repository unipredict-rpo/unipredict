"""Oddaja napovedi z zastavkom. Oddane napovedi ni mogoče spremeniti."""

from sqlalchemy.exc import IntegrityError

from app.database import db
from app.database.poizvedbe import get_prediction
from app.models import (
    DA, NE, STANJE_ODPRT, VLOGA_STUDENT, Event, Prediction, User, zdaj,
)
from app.services.events import v_utc
from app.services.scoring import meje_tedna, stanje_tock

NAJMANJSI_ZASTAVEK = 50
NAJVECJI_ZASTAVEK = 500
KORAK = 50


class PredictionError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def _preveri_vnos(answer, stake):
    if answer not in (DA, NE):
        raise PredictionError("Napoved mora biti DA ali NE.")
    if (type(stake) is not int
            or not NAJMANJSI_ZASTAVEK <= stake <= NAJVECJI_ZASTAVEK
            or stake % KORAK != 0):
        raise PredictionError("Zastaviš lahko od 50 do 500 točk po korakih 50.")


def submit_prediction(user_id, event_id, answer, stake, cas=None):
    """Shrani napoved. Parameter cas je namenjen testom."""
    _preveri_vnos(answer, stake)

    # Zaklep uporabnika: dve hkratni zahtevi ne moreta porabiti istih točk.
    user = db.session.get(User, user_id, with_for_update=True)
    if user is None or user.role != VLOGA_STUDENT:
        raise PredictionError("Napoved lahko odda samo študent.", 403)

    # Deljeni zaklep: med oddajo se dogodek ne more spremeniti.
    event = db.session.get(Event, event_id, with_for_update={"read": True})
    if event is None:
        raise PredictionError("Dogodek ne obstaja.", 404)

    cas = cas or zdaj()
    rok = v_utc(event.deadline)
    if event.status != STANJE_ODPRT or cas >= rok:
        raise PredictionError("Napovedi za ta dogodek ni več mogoče oddati.", 409)
    zacetek, konec = meje_tedna(cas)
    if not zacetek <= rok < konec:
        raise PredictionError("Napovedati je mogoče samo dogodke tekočega tedna.", 409)
    if get_prediction(user_id, event_id) is not None:
        raise PredictionError("Napoved je že oddana in je ni mogoče spremeniti.", 409)
    if stake > stanje_tock(user_id, cas):
        raise PredictionError("Nimaš dovolj točk.", 409)

    prediction = Prediction(user_id=user_id, event_id=event_id,
                            answer=answer, stake=stake, created_at=cas)
    db.session.add(prediction)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if get_prediction(user_id, event_id) is not None:
            raise PredictionError(
                "Napoved je že oddana in je ni mogoče spremeniti.", 409) from None
        raise
    return prediction


def prediction_payload(prediction):
    return {
        "id": prediction.id,
        "user_id": prediction.user_id,
        "event_id": prediction.event_id,
        "answer": prediction.answer,
        "stake": prediction.stake,
        "created_at": v_utc(prediction.created_at).isoformat().replace("+00:00", "Z"),
    }