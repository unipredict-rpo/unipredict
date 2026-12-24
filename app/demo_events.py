"""Testni dogodki za predogled strani."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.models import DA, NE, STANJE_ODPRT, STANJE_RAZVELJAVLJEN, STANJE_ZAKLJUCEN


FEATURED_EVENT = ("Fakulteta", "Ali bo več kot 70 % študentov uspešno opravilo zimsko izpitno obdobje?", 412, 64, {"answer": DA, "stake": 50},
     "DA, če uradni podatki UM potrdijo več kot 70-odstotno uspešnost v zimskem izpitnem obdobju. Sicer NE.")

DEMO_EVENTS = [
    ('Šport', 'Ali bo FERI zmagal na košarkarskem turnirju?', 128, 64, {"answer": NE, "stake": 100},
     "DA, če organizator košarkarskega turnirja razglasi FERI za zmagovalca. Sicer NE."),
    ('Kultura', 'Ali bo študentski koncert razprodan?', 156, 78, None,
     "DA, če prodajalec vstopnic do začetka koncerta označi koncert kot razprodan. Sicer NE."),
    ('Študentsko življenje', 'Ali bo knjižnica podaljšala odpiralni čas?', 92, 43, None,
     "DA, če knjižnica v uradnem obvestilu podaljša odpiralni čas. Sicer NE."),
    ('Fakulteta', 'Ali bo na študentskem sejmu več kot 1.000 obiskovalcev?', 204, 57, {"answer": DA, "stake": 150},
     "DA, če organizator sejma v končnem poročilu potrdi več kot 1.000 obiskovalcev. Sicer NE."),
    ('Fakulteta', 'Ali bo pri linearni algebri razpisan dodatni rok?', 178, 55, None,
     "DA, če je v sistemu AIPS objavljen dodaten izpitni rok za linearno algebro. Sicer NE."),
    ('Šport', 'Ali bo ekipa UM osvojila pokal v odbojki?', 115, 62, {"answer": NE, "stake": 200},
     "DA, če je ekipa UM v končnem zapisniku odbojkarskega pokala na prvem mestu. Sicer NE."),
    ('Študentsko življenje', 'Ali bodo v menzi ponudili nov veganski meni?', 83, 72, None,
     "DA, če je na objavljenem jedilniku menze nov veganski meni. Sicer NE."),
    ('Fakulteta', 'Ali bo prvi rok iz programiranja opravila več kot polovica študentov?', 212, 61, None,
     "DA, če po objavi rezultatov prvi rok opravi več kot polovica študentov, ki so pristopili. Sicer NE."),
    ('Fakulteta', 'Ali bo na hekatonu sodelovalo vsaj 20 ekip?', 147, 68, {"answer": DA, "stake": 250},
     "DA, če organizator hekatona potrdi udeležbo vsaj 20 ekip. Sicer NE."),
    ('Šport', 'Ali bo na študentskem teku več kot 300 tekačev?', 93, 38, None,
     "DA, če uradni seznam rezultatov teka vsebuje več kot 300 uvrščenih tekačev. Sicer NE."),
    ('Vreme', 'Ali bo v Mariboru ob začetku dogodka deževalo?', 135, 44, None,
     "DA, če postaja ARSO Maribor ob začetku dogodka zabeleži dež. Sicer NE."),
    ('Študentsko življenje', 'Ali bo čitalnica odprta tudi ob nedeljah?', 162, 59, {"answer": NE, "stake": 50},
     "DA, če je po objavljenem urniku čitalnica odprta tudi ob nedeljah. Sicer NE."),
    ('Kultura', 'Ali bo študentska gledališka predstava razprodana?', 74, 81, None,
     "DA, če organizator do začetka predstave proda vse vstopnice. Sicer NE."),
    ('Fakulteta', 'Ali bo povprečna ocena pri operacijskih sistemih višja od 7?', 201, 49, {"answer": DA, "stake": 100},
     "DA, če je po podatkih izvajalca predmeta povprečna ocena višja od 7. Sicer NE."),
    ('Šport', 'Ali bo finale v futsalu odločeno po kazenskih strelih?', 87, 32, None,
     "DA, če uradni zapisnik finala potrdi odločitev po kazenskih strelih. Sicer NE."),
    ('Študentsko življenje', 'Ali bodo ob fakulteti postavili nova stojala za kolesa?', 102, 67, None,
     "DA, če fakulteta do začetka dogodka potrdi namestitev novih stojal za kolesa. Sicer NE."),
    ('Fakulteta', 'Ali bo na kariernem sejmu več kot 40 podjetij?', 235, 76, {"answer": NE, "stake": 150},
     "DA, če je na končnem seznamu razstavljavcev več kot 40 podjetij. Sicer NE."),
    ('Šport', 'Ali bo na šahovskem turnirju zmagal študent FERI?', 69, 41, None,
     "DA, če je na uradni končni lestvici na prvem mestu študent FERI. Sicer NE."),
    ('Vreme', 'Ali bo temperatura v Mariboru ob začetku dogodka nad 10 °C?', 119, 53, None,
     "DA, če postaja ARSO Maribor ob začetku dogodka izmeri več kot 10 °C. Sicer NE."),
    ('Študentsko življenje', 'Ali bo študentski svet organiziral izmenjavo učbenikov?', 151, 84, {"answer": DA, "stake": 200},
     "DA, če študentski svet do začetka dogodka objavi vabilo na izmenjavo učbenikov. Sicer NE."),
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

    starts_at = deadline + timedelta(minutes=30)
    return {
        "starts_at": starts_at.isoformat(),
        "local_start": starts_at.astimezone(LOCAL_TIME),
        "deadline": deadline.isoformat(),
        "local_deadline": deadline.astimezone(LOCAL_TIME),
        "state": state,
        "result": result,
        "source": source,
    }
