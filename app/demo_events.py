"""Testni dogodki za predogled strani."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.models import DA, STANJE_ODPRT, STANJE_RAZVELJAVLJEN, STANJE_ZAKLJUCEN


FEATURED_EVENT = ("Izpiti", "Ali bo več kot 70 % študentov uspešno opravilo zimsko izpitno obdobje?", 412, 64, False)

DEMO_EVENTS = [
    ('Šport', 'Ali bo FERI zmagal na košarkarskem turnirju?', 128, 64, True),
    ('Dogodki', 'Ali bo študentski koncert razprodan?', 156, 78, False),
    ('Študentsko življenje', 'Ali bo knjižnica podaljšala odpiralni čas?', 92, 43, False),
    ('Dogodki', 'Ali bo na študentskem sejmu več kot 1.000 obiskovalcev?', 204, 57, True),
    ('Izpiti', 'Ali bo pri linearni algebri razpisan dodatni rok?', 178, 55, False),
    ('Šport', 'Ali bo ekipa UM osvojila pokal v odbojki?', 115, 62, True),
    ('Študentsko življenje', 'Ali bodo v menzi ponudili nov veganski meni?', 83, 72, False),
    ('Izpiti', 'Ali bo prvi rok iz programiranja opravila več kot polovica študentov?', 212, 61, False),
    ('Dogodki', 'Ali bo na hekatonu sodelovalo vsaj 20 ekip?', 147, 68, True),
    ('Šport', 'Ali bo na študentskem teku več kot 300 tekačev?', 93, 38, False),
    ('Izpiti', 'Ali bodo rezultati iz računalniških arhitektur objavljeni do petka?', 135, 44, False),
    ('Študentsko življenje', 'Ali bo čitalnica odprta tudi ob nedeljah?', 162, 59, True),
    ('Dogodki', 'Ali bo delavnica robotike zapolnila vsa mesta?', 74, 81, False),
    ('Izpiti', 'Ali bo povprečna ocena pri operacijskih sistemih višja od 7?', 201, 49, True),
    ('Šport', 'Ali bo finale v futsalu odločeno po kazenskih strelih?', 87, 32, False),
    ('Študentsko življenje', 'Ali bodo ob fakulteti postavili nova stojala za kolesa?', 102, 67, False),
    ('Dogodki', 'Ali bo na kariernem sejmu več kot 40 podjetij?', 235, 76, True),
    ('Šport', 'Ali bo na šahovskem turnirju zmagal študent FERI?', 69, 41, False),
    ('Izpiti', 'Ali bo na zadnjem izpitnem roku več kot 50 prijavljenih?', 119, 53, False),
    ('Študentsko življenje', 'Ali bo študentski svet organiziral izmenjavo učbenikov?', 151, 84, True),
]

# primeri vseh prikazov do povezave z api-jem
DEMO_DETAILS = {
    0: ("2027-02-19T17:00:00+00:00", STANJE_ODPRT, None, None),
    2: ("2026-12-22T17:00:00+00:00", STANJE_ODPRT, None, None),
    3: ("2026-12-20T17:00:00+00:00", STANJE_ZAKLJUCEN, DA, "Testni vir: obvestilo knjižnice"),
    4: ("2026-12-21T17:00:00+00:00", STANJE_RAZVELJAVLJEN, None, None),
}

LOCAL_TIME = ZoneInfo("Europe/Ljubljana")


def demo_event_details(event_id, now=None):
    """Pripravi rok, stanje in izid za prikaz na strani."""
    deadline, status, result, source = DEMO_DETAILS.get(
        event_id, ("2027-02-26T17:00:00+00:00", STANJE_ODPRT, None, None)
    )
    deadline = datetime.fromisoformat(deadline)
    if now is None:
        now = datetime.now(timezone.utc)

    if status == STANJE_RAZVELJAVLJEN:
        state = "cancelled"
    elif result:
        state = "resolved"
    elif status == STANJE_ZAKLJUCEN or now >= deadline:
        state = "waiting"
    else:
        state = "open"

    return {
        "deadline": deadline.isoformat(),
        "local_deadline": deadline.astimezone(LOCAL_TIME),
        "state": state,
        "result": result,
        "source": source,
    }
