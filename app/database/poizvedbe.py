"""Funkcije za dostop do podatkov (naloga 2.5).

Pogoste poizvedbe v bazo na enem mestu, da jih ni treba pisati v vsakem delu
posebej. Funkcije samo berejo podatke, pravila igre so v ``app/services``.
Vsi časi so v UTC.
"""

from datetime import datetime, timezone

from sqlalchemy.orm import contains_eager, selectinload

from app.database import db
from app.models import DA, NE, STANJE_ODPRT, Category, Event, Faculty, Prediction, User


# Šifranti

def get_faculties():
    """Vrne vse fakultete, razvrščene po kratici (za izbiro ob registraciji)."""
    return db.session.scalars(db.select(Faculty).order_by(Faculty.short_name)).all()


def get_categories():
    """Vrne vse kategorije, razvrščene po imenu (za filter dogodkov)."""
    return db.session.scalars(db.select(Category).order_by(Category.name)).all()


# Uporabniki

def get_user_by_email(email):
    """Vrne uporabnika z danim e-naslovom ali None."""
    return db.session.scalar(db.select(User).filter_by(email=email))


def get_user_by_username(username):
    """Vrne uporabnika z danim vzdevkom ali None."""
    return db.session.scalar(db.select(User).filter_by(username=username))


# Dogodki

def get_event(event_id):
    """Vrne dogodek z danim id ali None."""
    return db.session.get(Event, event_id)


def list_events(status=None, category_id=None):
    """Vrne dogodke od najnovejšega naprej (po ``created_at``).

    Po želji samo dogodke z danim stanjem ali iz dane kategorije.
    """
    poizvedba = (
        db.select(Event)
        .options(selectinload(Event.category))
        .order_by(Event.created_at.desc(), Event.id.desc())
    )
    if status is not None:
        poizvedba = poizvedba.filter(Event.status == status)
    if category_id is not None:
        poizvedba = poizvedba.filter(Event.category_id == category_id)
    return db.session.scalars(poizvedba).all()


def list_open_events(category_id=None, zdaj=None):
    """Vrne dogodke, na katere je še mogoče oddati napoved.

    To so dogodki v stanju ``open``, ki jim rok še ni potekel. Najprej so tisti,
    ki jim rok poteče najprej. ``zdaj`` je namenjen testom.
    """
    zdaj = zdaj or datetime.now(timezone.utc)
    poizvedba = (
        db.select(Event)
        .options(selectinload(Event.category))
        .filter(Event.status == STANJE_ODPRT, Event.deadline > zdaj)
        .order_by(Event.deadline, Event.id)
    )
    if category_id is not None:
        poizvedba = poizvedba.filter(Event.category_id == category_id)
    return db.session.scalars(poizvedba).all()


# Napovedi

def get_prediction(user_id, event_id):
    """Vrne napoved uporabnika za dogodek ali None, če je še ni oddal."""
    return db.session.scalar(db.select(Prediction).filter_by(user_id=user_id, event_id=event_id))


def list_user_predictions(user_id):
    """Vrne vse napovedi uporabnika skupaj z dogodki, najnovejše najprej (zgodovina)."""
    poizvedba = (
        db.select(Prediction)
        .options(selectinload(Prediction.event))
        .filter(Prediction.user_id == user_id)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
    )
    return db.session.scalars(poizvedba).all()


def list_user_predictions_between(user_id, od, do):
    """Vrne napovedi uporabnika za dogodke, ki imajo rok za napoved v [od, do).

    Za izračun tedenskih točk, ker teden določa rok za napoved. Vsaka napoved
    ima naložen tudi dogodek (``napoved.event.result``, ``napoved.event.status``).
    """
    poizvedba = (
        db.select(Prediction)
        .join(Prediction.event)
        .options(contains_eager(Prediction.event))
        .filter(Prediction.user_id == user_id, Event.deadline >= od, Event.deadline < do)
        .order_by(Event.deadline, Prediction.id)
    )
    return db.session.scalars(poizvedba).all()


def prediction_counts(event_ids):
    """Vrne število napovedi DA in NE za vsak dogodek.

    Primer: ``{1: {"DA": 3, "NE": 1}, 2: {"DA": 0, "NE": 0}}``. Vse dogodke
    prešteje z eno poizvedbo, ne z eno za vsak dogodek posebej.
    """
    stevci = {event_id: {DA: 0, NE: 0} for event_id in event_ids}
    if not stevci:
        return stevci

    vrstice = db.session.execute(
        db.select(Prediction.event_id, Prediction.answer, db.func.count(Prediction.id))
        .filter(Prediction.event_id.in_(list(stevci)))
        .group_by(Prediction.event_id, Prediction.answer)
    ).all()
    for event_id, odgovor, stevilo in vrstice:
        if odgovor in (DA, NE):
            stevci[event_id][odgovor] = stevilo
    return stevci


def yes_percent(stevec):
    """Iz enega zapisa ``prediction_counts`` vrne delež DA v odstotkih ali None brez napovedi."""
    skupaj = stevec[DA] + stevec[NE]
    if skupaj == 0:
        return None
    return round(100 * stevec[DA] / skupaj)
