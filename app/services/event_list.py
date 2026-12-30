"""Javni seznam dogodkov in podrobnosti posameznega dogodka."""
from app.database import db
from app.models import Event


class EventListError(Exception):
    """Napaka pri branju dogodkov za obravnavo v API-ju."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def list_events():
    """Vrne dogodke v vseh stanjih, od največjega ID-ja navzdol."""
    query = db.select(Event).order_by(Event.id.desc())
    return db.session.scalars(query).all()


def get_event(event_id):
    """Vrne dogodek po ID-ju. Prijava za ogled ni potrebna."""
    if type(event_id) is not int or not 1 <= event_id <= 2_147_483_647:
        raise EventListError("Neveljaven ID dogodka.")

    event = db.session.get(Event, event_id)
    if event is None:
        raise EventListError("Dogodek ne obstaja.", 404)
    return event
