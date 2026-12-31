"""Testni dogodki za predogled strani."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.models import DA, NE, STANJE_ODPRT, STANJE_RAZVELJAVLJEN, STANJE_ZAKLJUCEN
from app.services.scoring import ZACETNE_TEDENSKE_TOCKE, dobicek_napovedi, meje_tedna, sprememba_stanja


FEATURED_EVENT = ("Fakulteta", "Ali bo več kot 70 % študentov uspešno opravilo zimsko izpitno obdobje?", 412, 64, {"answer": DA, "stake": 50},
     "DA, če uradni podatki UM potrdijo več kot 70-odstotno uspešnost v zimskem izpitnem obdobju. Sicer NE.")

DEMO_EVENTS = [
    ('Šport', 'Ali bo FERI zmagal na košarkarskem turnirju?', 128, 64, {"answer": NE, "stake": 100},
     "DA, če organizator košarkarskega turnirja razglasi FERI za zmagovalca. Sicer NE."),
    ('Kultura', 'Ali bo študentski koncert razprodan?', 156, 78, {"answer": DA, "stake": 100},
     "DA, če prodajalec vstopnic do začetka koncerta označi koncert kot razprodan. Sicer NE."),
    ('Študentsko življenje', 'Ali bo knjižnica podaljšala odpiralni čas?', 92, 43, {"answer": DA, "stake": 100},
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

LOCAL_TIME = ZoneInfo("Europe/Ljubljana")


def event_state(deadline, status, result, now):
    """Teden napovedi določa rok v lokalnem času."""
    if status == STANJE_RAZVELJAVLJEN:
        return "cancelled"
    if result:
        return "resolved"
    if status == STANJE_ZAKLJUCEN or now >= deadline:
        return "waiting"
    if deadline.astimezone(LOCAL_TIME).isocalendar()[:2] != now.astimezone(LOCAL_TIME).isocalendar()[:2]:
        return "upcoming"
    return "open"


def demo_event_details(event_id, now=None):
    """Pripravi testne termine glede na ponedeljek tekočega tedna."""
    if now is None:
        now = datetime.now(timezone.utc)
    local = now.astimezone(LOCAL_TIME)
    monday = local.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=local.weekday())
    sunday = monday + timedelta(days=6)
    # dan glede na ponedeljek, ura roka, stanje, izid in vir
    examples = {
        2: (-1, 19, STANJE_ODPRT, None, None),
        3: (-3, 12, STANJE_ZAKLJUCEN, DA, "Testni vir: obvestilo knjižnice"),
        4: (-2, 9, STANJE_RAZVELJAVLJEN, None, None),
        6: (-4, 18, STANJE_ZAKLJUCEN, NE, "Testni vir: zapisnik finala"),
        9: (0, 0, STANJE_ZAKLJUCEN, DA, "Testni vir: seznam ekip"),
        12: (-1, 11, STANJE_ZAKLJUCEN, DA, "Testni vir: urnik čitalnice"),
        14: (-5, 16, STANJE_ZAKLJUCEN, NE, "Testni vir: rezultati izpita"),
        17: (-6, 14, STANJE_ZAKLJUCEN, NE, "Testni vir: seznam razstavljavcev"),
        20: (-3, 15, STANJE_ZAKLJUCEN, DA, "Testni vir: študentski svet"),
        11: (8, 15, STANJE_ODPRT, None, None),
        19: (9, 11, STANJE_ODPRT, None, None),
    }
    day, hour, status, result, source = examples.get(
        event_id, (4 + event_id % 3, 12 + event_id % 9, STANJE_ODPRT, None, None)
    )
    local_deadline = monday + timedelta(days=day, hours=hour)
    # odprta primera za preizkus obrazca in ze oddane napovedi
    if event_id in (1, 5):
        local_deadline = sunday.replace(hour=23, minute=59, second=59, microsecond=999999)
    deadline = local_deadline.astimezone(timezone.utc)
    starts_at = deadline + timedelta(minutes=30)
    return {
        "starts_at": starts_at.isoformat().replace("+00:00", "Z"),
        "local_start": starts_at.astimezone(LOCAL_TIME),
        "deadline": deadline.isoformat().replace("+00:00", "Z"),
        "local_deadline": local_deadline,
        "status": status,
        "state": event_state(deadline, status, result, now),
        "result": result,
        "source": source,
    }


def demo_admin_events():
    """Enaki primeri kot na začetni strani, brez osebne napovedi."""
    events = []
    for event_id, event in enumerate([FEATURED_EVENT, *DEMO_EVENTS]):
        category, question, count, _, _, criterion = event
        details = demo_event_details(event_id)
        events.append(dict(
            id=event_id, question=question, category=category, criterion=criterion,
            count=count, deadline=details["deadline"], starts_at=details["starts_at"],
            result=details["result"], result_source=details["source"],
            cancelled=details["state"] == "cancelled",
        ))
    return events


def demo_prediction_stats(now=None):
    """Isti dogodki in vložki za osebni pregled, profil in stanje v meniju."""
    now = now or datetime.now(timezone.utc)
    start, end = meje_tedna(now)
    available = ZACETNE_TEDENSKE_TOCKE
    week_profit = 0
    history = []
    changes = []
    for event_id, event in enumerate([FEATURED_EVENT, *DEMO_EVENTS]):
        category, question, _, _, prediction, _ = event
        if not prediction:
            continue
        details = demo_event_details(event_id, now)
        deadline = details["local_deadline"]
        args = (prediction["answer"], prediction["stake"], details["status"], details["result"])
        profit = dobicek_napovedi(*args)
        if start <= deadline < end:
            available += sprememba_stanja(*args)
            week_profit += profit
        state = details["state"]
        if state == "resolved":
            state = "correct" if prediction["answer"] == details["result"] else "wrong"
        # do povezave z api je cas oddaje ponazorjen s testnim terminom
        submitted = min(deadline, now.astimezone(LOCAL_TIME)) - timedelta(minutes=event_id + 1)
        changes.append((submitted, "Oddana napoved", -prediction["stake"]))
        if state == "correct":
            changes.append((details["local_start"], "Uspešna napoved", 2 * prediction["stake"]))
        elif state == "cancelled":
            changes.append((deadline, "Vrnjen vložek", prediction["stake"]))
        history.append(dict(
            event_id=event_id, question=question, category=category, **prediction,
            state=state, active=state in ("open", "waiting", "upcoming"),
            profit=profit, submitted_at=submitted,
        ))

    history.sort(key=lambda row: row["submitted_at"], reverse=True)
    active = sum(row["active"] for row in history)
    resolved = [row for row in history if row["state"] in ("correct", "wrong")]
    correct = sum(row["state"] == "correct" for row in resolved)
    return dict(
        history=history, changes=sorted(changes, reverse=True),
        total_predictions=len(history), active=active,
        finished=len(history) - active, available_points=available,
        success_label=f"{100 * correct / len(resolved):.0f} %" if resolved else "—",
        week_profit=week_profit, profit=sum(row["profit"] for row in resolved),
    )
