"""Testi ukaza za testne podatke."""

from collections import defaultdict
from datetime import datetime, timezone

import pytest

from app import create_app
from app.database import db
from app.database.testni_podatki import DOMENA, napolni_testne_podatke
from app.models import STANJE_ODPRT, STANJE_RAZVELJAVLJEN, STANJE_ZAKLJUCEN, Event, Prediction, User
from app.services.scoring import meje_tedna, stanje_tock

ZDAJ = datetime(2026, 12, 29, 20, 0, tzinfo=timezone.utc)  # torek


@pytest.fixture
def app(monkeypatch):
    """Aplikacija z začasno bazo SQLite in začetnimi podatki."""
    monkeypatch.setenv("ADMIN_PASSWORD", "testnogeslo12345")
    app = create_app("sqlite://")
    with app.app_context():
        db.create_all()
        assert app.test_cli_runner().invoke(args=["seed"]).exit_code == 0
        yield app


def test_doda_podatke_v_vseh_stanjih(app):
    stevilo = napolni_testne_podatke("testnogeslo12345", zdaj=ZDAJ)
    assert stevilo["studentov"] == 20
    assert stevilo["dogodkov"] == 13

    stanja = {d.status for d in db.session.scalars(db.select(Event))}
    assert stanja == {STANJE_ODPRT, STANJE_ZAKLJUCEN, STANJE_RAZVELJAVLJEN}


def test_samo_izmisljeni_studenti(app):
    napolni_testne_podatke("testnogeslo12345", zdaj=ZDAJ)
    studenti = db.session.scalars(db.select(User).filter_by(role="student")).all()
    assert studenti and all(s.email.endswith("@" + DOMENA) for s in studenti)


def test_napovedi_pred_rokom_in_v_istem_tednu(app):
    napolni_testne_podatke("testnogeslo12345", zdaj=ZDAJ)
    for napoved in db.session.scalars(db.select(Prediction)):
        rok = napoved.event.deadline.replace(tzinfo=timezone.utc)
        oddana = napoved.created_at.replace(tzinfo=timezone.utc)
        assert oddana <= rok
        assert meje_tedna(oddana) == meje_tedna(rok)


def test_tedenski_zastavki_najvec_1000(app):
    napolni_testne_podatke("testnogeslo12345", zdaj=ZDAJ)
    vsote = defaultdict(int)
    for napoved in db.session.scalars(db.select(Prediction)):
        rok = napoved.event.deadline.replace(tzinfo=timezone.utc)
        vsote[(napoved.user_id, meje_tedna(rok))] += napoved.stake
    assert max(vsote.values()) <= 1000


def test_stanje_tock_ni_negativno(app):
    napolni_testne_podatke("testnogeslo12345", zdaj=ZDAJ)
    for student in db.session.scalars(db.select(User).filter_by(role="student")):
        assert stanje_tock(student.id, ZDAJ) >= 0


def test_ukaz_dvakrat_in_brez_seed(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["testni-podatki"]).exit_code == 0

    drugic = runner.invoke(args=["testni-podatki"])
    assert drugic.exit_code != 0
    assert "že obstajajo" in drugic.output


def test_brez_seed(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "testnogeslo12345")
    app = create_app("sqlite://")
    with app.app_context():
        db.create_all()
        rezultat = app.test_cli_runner().invoke(args=["testni-podatki"])
        assert rezultat.exit_code != 0
        assert "seed" in rezultat.output
