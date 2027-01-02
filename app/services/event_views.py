from datetime import datetime, timezone

from app.database.poizvedbe import (
    get_event,
    list_events,
    list_user_predictions,
    prediction_counts,
    yes_percent
)
from app.demo_events import event_state, LOCAL_TIME
from app.services.events import v_utc
from app.services.predictions import prediction_payload
from app.models import DA, NE


def pripravi_dogodek(dogodek, stevec, napoved):
    deadline = v_utc(dogodek.deadline)
    starts_at = v_utc(dogodek.starts_at)

    event = (
        dogodek.category.name,
        dogodek.question,
        stevec[DA] + stevec[NE],
        yes_percent(stevec),
        prediction_payload(napoved) if napoved is not None else None,
        dogodek.criterion
    )

    details = {
        "id": dogodek.id,
        "starts_at": starts_at.isoformat().replace("+00:00", "Z"),
        "local_start": starts_at.astimezone(LOCAL_TIME),
        "deadline": deadline.isoformat().replace("+00:00", "Z"),
        "local_deadline": deadline.astimezone(LOCAL_TIME),
        "status": dogodek.status,
        "state": event_state(
            deadline,
            dogodek.status,
            dogodek.result,
            datetime.now(timezone.utc)
        ),
        "result": dogodek.result,
        "source": dogodek.result_source
    }

    return event, details


def pripravi_dogodke(user_id=None):
    dogodki = list_events()

    stevci = prediction_counts([
        dogodek.id for dogodek in dogodki
    ])

    napovedi = {}

    if user_id is not None:
        for napoved in list_user_predictions(user_id):
            napovedi[napoved.event_id] = napoved

    predictions = []
    event_details = []

    for dogodek in dogodki:
        event, details = pripravi_dogodek(
            dogodek,
            stevci[dogodek.id],
            napovedi.get(dogodek.id)
        )

        predictions.append(event)
        event_details.append(details)

    return predictions, event_details


def pripravi_podrobnosti(event_id, user_id=None):
    dogodek = get_event(event_id)

    if dogodek is None:
        return None

    stevci = prediction_counts([event_id])
    napoved = None

    if user_id is not None:
        for element in list_user_predictions(user_id):
            if element.event_id == event_id:
                napoved = element
                break

    return pripravi_dogodek(
        dogodek,
        stevci[event_id],
        napoved
    )