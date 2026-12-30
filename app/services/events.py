"""Ustvarjanje, urejanje, brisanje, izidi in razveljavitev dogodkov."""

from datetime import datetime, timezone

from app.database import db
from app.models import (
    DA, NE, STANJE_ODPRT, STANJE_RAZVELJAVLJEN, STANJE_ZAKLJUCEN,
    Category, Event, Prediction, zdaj,
)

POLJA = {"question", "criterion", "category_id", "deadline", "starts_at"}


class EventError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def v_utc(cas):
    """SQLite vrne čas brez pasu, shranjen pa je v UTC."""
    if cas.tzinfo is None:
        return cas.replace(tzinfo=timezone.utc)
    return cas.astimezone(timezone.utc)


def _besedilo(vrednost, ime, najvec):
    if not isinstance(vrednost, str) or not 1 <= len(vrednost.strip()) <= najvec:
        raise EventError(f"Polje {ime} mora imeti od 1 do {najvec} znakov.")
    return vrednost.strip()


def _cas(vrednost, ime):
    napaka = EventError(f"Polje {ime} mora biti čas v UTC, npr. 2026-12-21T12:00:00Z.")
    if not isinstance(vrednost, str) or not vrednost.endswith("Z"):
        raise napaka
    try:
        return v_utc(datetime.fromisoformat(vrednost))
    except ValueError:
        raise napaka from None


def _preveri(data, obvezna):
    """Preveri podana polja in vrne pretvorjene vrednosti."""
    if not isinstance(data, dict) or not data or set(data) - POLJA:
        raise EventError("Neveljavni podatki.")
    if obvezna and POLJA - set(data):
        raise EventError("Manjkajo obvezna polja.")
    cisto = {}
    if "question" in data:
        cisto["question"] = _besedilo(data["question"], "question", 255)
    if "criterion" in data:
        cisto["criterion"] = _besedilo(data["criterion"], "criterion", 2000)
    if "category_id" in data:
        kategorija = data["category_id"]
        if (type(kategorija) is not int or not 0 < kategorija <= 2_147_483_647
                or db.session.get(Category, kategorija) is None):
            raise EventError("Kategorija ne obstaja.")
        cisto["category_id"] = kategorija
    for ime in ("deadline", "starts_at"):
        if ime in data:
            cisto[ime] = _cas(data[ime], ime)
    return cisto


def _preveri_roke(deadline, starts_at, nov_rok):
    if nov_rok and deadline <= zdaj():
        raise EventError("Rok za napoved mora biti v prihodnosti.")
    if deadline > starts_at:
        raise EventError("Rok za napoved ne sme biti po začetku dogodka.")


def _zakleni(event_id):
    """Zaklene vrstico, da med preverjanjem nihče ne odda napovedi."""
    dogodek = db.session.get(Event, event_id, with_for_update=True)
    if dogodek is None:
        raise EventError("Dogodek ne obstaja.", 404)
    return dogodek


def _ima_napovedi(event_id):
    poizvedba = db.select(Prediction.id).filter_by(event_id=event_id).limit(1)
    return db.session.scalar(poizvedba) is not None


def create_event(data, admin_id):
    polja = _preveri(data, obvezna=True)
    _preveri_roke(polja["deadline"], polja["starts_at"], nov_rok=True)
    dogodek = Event(**polja, created_by=admin_id, status=STANJE_ODPRT)
    db.session.add(dogodek)
    db.session.commit()
    return dogodek


def update_event(event_id, data):
    polja = _preveri(data, obvezna=False)
    dogodek = _zakleni(event_id)
    if dogodek.status != STANJE_ODPRT:
        raise EventError("Urediti je mogoče samo odprt dogodek.", 409)

    rok = polja.get("deadline", v_utc(dogodek.deadline))
    nov_rok = rok != v_utc(dogodek.deadline)
    novo_vprasanje = polja.get("question", dogodek.question) != dogodek.question
    zacetek = polja.get("starts_at", v_utc(dogodek.starts_at))
    nov_zacetek = zacetek != v_utc(dogodek.starts_at)
    if (nov_rok or novo_vprasanje or nov_zacetek) and _ima_napovedi(event_id):
        raise EventError(
            "Po prvi napovedi vprašanja, roka in začetka ni mogoče spremeniti.", 409)
    _preveri_roke(rok, zacetek, nov_rok)

    for ime, vrednost in polja.items():
        setattr(dogodek, ime, vrednost)
    db.session.commit()
    return dogodek


def delete_event(event_id):
    dogodek = _zakleni(event_id)
    if _ima_napovedi(event_id):
        raise EventError("Dogodka z napovedmi ni mogoče izbrisati, lahko ga razveljaviš.", 409)
    db.session.delete(dogodek)
    db.session.commit()


def set_result(event_id, data, cas=None):
    """Vnese ali popravi izid. Parameter cas je namenjen testom."""
    if not isinstance(data, dict) or set(data) != {"result", "result_source"}:
        raise EventError("Podati je treba izid in vir.")
    if data["result"] not in (DA, NE):
        raise EventError("Izid mora biti DA ali NE.")
    vir = _besedilo(data["result_source"], "result_source",
                    Event.result_source.type.length or 2000)

    dogodek = _zakleni(event_id)
    if dogodek.status == STANJE_RAZVELJAVLJEN:
        raise EventError("Razveljavljenemu dogodku ni mogoče vnesti izida.", 409)
    if (cas or zdaj()) < v_utc(dogodek.deadline):
        raise EventError("Izid je mogoče vnesti šele po roku za napoved.", 409)

    dogodek.status = STANJE_ZAKLJUCEN
    dogodek.result = data["result"]
    dogodek.result_source = vir
    db.session.commit()
    return dogodek


def cancel_event(event_id):
    """Razveljavi odprt dogodek. Točke se povrnejo same, ker se računajo sproti."""
    dogodek = _zakleni(event_id)
    if dogodek.status != STANJE_ODPRT:
        raise EventError("Razveljaviti je mogoče samo dogodek brez izida, "
                         "ki še ni razveljavljen.", 409)
    dogodek.status = STANJE_RAZVELJAVLJEN
    db.session.commit()
    return dogodek


def event_payload(dogodek):
    def zapis(cas):
        return v_utc(cas).isoformat().replace("+00:00", "Z")

    return {
        "id": dogodek.id,
        "question": dogodek.question,
        "criterion": dogodek.criterion,
        "category_id": dogodek.category_id,
        "deadline": zapis(dogodek.deadline),
        "starts_at": zapis(dogodek.starts_at),
        "status": dogodek.status,
        "result": dogodek.result,
        "result_source": dogodek.result_source,
    }