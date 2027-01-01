"""Testi funkcij za dostop do podatkov."""

from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.database import db
from app.database import poizvedbe
from app.models import (
    DA,
    NE,
    STANJE_ODPRT,
    STANJE_ZAKLJUCEN,
    Category,
    Event,
    Faculty,
    Prediction,
    User,
)

ZDAJ = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def app():
    """Aplikacija z začasno bazo SQLite v pomnilniku in ustvarjenimi tabelami."""
    app = create_app("sqlite://")
    with app.app_context():
        db.create_all()
        yield app


@pytest.fixture
def podatki(app):
    """Dve fakulteti, dve kategoriji, admin, študentka in trije dogodki."""
    feri = Faculty(name="Fakulteta za elektrotehniko", short_name="FERI")
    epf = Faculty(name="Ekonomsko-poslovna fakulteta", short_name="EPF")
    vreme = Category(name="Vreme")
    sport = Category(name="Šport")
    admin = User(email="admin@test.si", username="admin", password_hash="x", role="admin")
    ana = User(email="ana@student.um.si", username="ana", password_hash="x", faculty=feri)

    def dogodek(vprasanje, kategorija, rok, ustvarjen, stanje=STANJE_ODPRT, izid=None):
        return Event(
            question=vprasanje,
            criterion="Kriterij",
            category=kategorija,
            deadline=rok,
            starts_at=rok + timedelta(hours=1),
            status=stanje,
            result=izid,
            creator=admin,
            created_at=ustvarjen,
        )

    star = dogodek("Star", vreme, ZDAJ - timedelta(days=1), ZDAJ - timedelta(days=5), STANJE_ZAKLJUCEN, DA)
    jutri = dogodek("Jutri", sport, ZDAJ + timedelta(days=1), ZDAJ - timedelta(days=2))
    cez_teden = dogodek("Čez teden", vreme, ZDAJ + timedelta(days=7), ZDAJ - timedelta(days=1))

    db.session.add_all([feri, epf, vreme, sport, admin, ana, star, jutri, cez_teden])
    db.session.commit()
    return {"ana": ana, "feri": feri, "vreme": vreme, "star": star, "jutri": jutri, "cez_teden": cez_teden}


def test_sifranti_razvrsceni(podatki):
    assert [f.short_name for f in poizvedbe.get_faculties()] == ["EPF", "FERI"]
    assert [k.name for k in poizvedbe.get_categories()] == ["Vreme", "Šport"]


def test_uporabnik_po_emailu_in_vzdevku(podatki):
    assert poizvedbe.get_user_by_email("ana@student.um.si").username == "ana"
    assert poizvedbe.get_user_by_username("ana").email == "ana@student.um.si"
    assert poizvedbe.get_user_by_email("nihce@test.si") is None


def test_dogodek_po_id(podatki):
    assert poizvedbe.get_event(podatki["jutri"].id).question == "Jutri"
    assert poizvedbe.get_event(9999) is None


def test_seznam_dogodkov_od_najnovejsega(podatki):
    assert [d.question for d in poizvedbe.list_events()] == ["Čez teden", "Jutri", "Star"]


def test_seznam_dogodkov_po_stanju_in_kategoriji(podatki):
    assert [d.question for d in poizvedbe.list_events(status=STANJE_ZAKLJUCEN)] == ["Star"]
    vreme = podatki["vreme"].id
    assert [d.question for d in poizvedbe.list_events(category_id=vreme)] == ["Čez teden", "Star"]


def test_odprti_dogodki_samo_pred_rokom(podatki):
    odprti = poizvedbe.list_open_events(zdaj=ZDAJ)
    assert [d.question for d in odprti] == ["Jutri", "Čez teden"]

    # Ko rok dogodka »Jutri« poteče, ga ni več med odprtimi, čeprav je še open.
    pozneje = ZDAJ + timedelta(days=2)
    assert [d.question for d in poizvedbe.list_open_events(zdaj=pozneje)] == ["Čez teden"]


def test_napoved_uporabnika(podatki):
    ana, jutri = podatki["ana"], podatki["jutri"]
    assert poizvedbe.get_prediction(ana.id, jutri.id) is None

    db.session.add(Prediction(user=ana, event=jutri, answer=DA, stake=100))
    db.session.commit()
    assert poizvedbe.get_prediction(ana.id, jutri.id).stake == 100


def test_zgodovina_napovedi(podatki):
    ana = podatki["ana"]
    db.session.add_all([
        Prediction(user=ana, event=podatki["star"], answer=NE, stake=50, created_at=ZDAJ - timedelta(days=3)),
        Prediction(user=ana, event=podatki["jutri"], answer=DA, stake=100, created_at=ZDAJ),
    ])
    db.session.commit()
    assert [n.event.question for n in poizvedbe.list_user_predictions(ana.id)] == ["Jutri", "Star"]


def test_napovedi_v_obdobju_po_roku(podatki):
    ana = podatki["ana"]
    for kljuc in ("star", "jutri", "cez_teden"):
        db.session.add(Prediction(user=ana, event=podatki[kljuc], answer=DA, stake=50))
    db.session.commit()

    od, do = ZDAJ - timedelta(days=2), ZDAJ + timedelta(days=2)
    napovedi = poizvedbe.list_user_predictions_between(ana.id, od, do)
    assert [n.event.question for n in napovedi] == ["Star", "Jutri"]


def test_stevilo_napovedi_in_delez_da(podatki):
    jutri, cez_teden = podatki["jutri"], podatki["cez_teden"]
    studenti = [
        User(email=f"s{i}@student.um.si", username=f"student{i}", password_hash="x", faculty=podatki["feri"])
        for i in range(4)
    ]
    db.session.add_all(studenti)
    for student, odgovor in zip(studenti, [DA, DA, DA, NE]):
        db.session.add(Prediction(user=student, event=jutri, answer=odgovor, stake=50))
    db.session.commit()

    stevci = poizvedbe.prediction_counts([jutri.id, cez_teden.id])
    assert stevci[jutri.id] == {DA: 3, NE: 1}
    assert stevci[cez_teden.id] == {DA: 0, NE: 0}
    assert poizvedbe.yes_percent(stevci[jutri.id]) == 75
    assert poizvedbe.yes_percent(stevci[cez_teden.id]) is None
    assert poizvedbe.prediction_counts([]) == {}
