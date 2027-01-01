from app.database import poizvedbe


class EventListError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def list_events(category_id=None):
    return poizvedbe.list_events(category_id=category_id)


def get_event(event_id):
    if type(event_id) is not int or not 1 <= event_id <= 2_147_483_647:
        raise EventListError("Neveljaven ID dogodka.")

    event = poizvedbe.get_event(event_id)

    if event is None:
        raise EventListError("Dogodek ne obstaja.", 404)

    return event