from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.database import db
from app.models import Category, Faculty, User, VLOGA_ADMIN, VLOGA_STUDENT, Event
from app.services.events import EventError, cancel_event, set_result
from app.services.predictions import submit_prediction
from app.services.scoring import stanje_tock

CAS = datetime(2027, 1, 6, 12, tzinfo=timezone.utc)  # sreda
ROK = CAS + timedelta(hours=1)
PO_ROKU = ROK + timedelta(hours=1)
ADMIN, STUDENT = 1, 2


@pytest.fixture(autouse=True)
def app():
    app = create_app("sqlite://")
    with app.app_context():
        db.create_all()
        db.session.add(Category(id=1, name="Vreme"))
        db.session.add(Faculty(id=1, name="Testna fakulteta", short_name="TF"))
        for user_id, ime, vloga in ((ADMIN, "admin", VLOGA_ADMIN),
                                    (STUDENT, "ana", VLOGA_STUDENT)):
            db.session.add(User(id=user_id, email=f"{ime}@test.si", username=ime,
                                password_hash="x", role=vloga,
                                faculty_id=1 if vloga == VLOGA_STUDENT else None))
        db.session.commit()
        yield app


@pytest.fixture
def dogodek_id():
    dogodek = Event(question="Ali bo snežilo?", criterion="ARSO", category_id=1,
                    deadline=ROK, starts_at=ROK, status="open", created_by=ADMIN)
    db.session.add(dogodek)
    db.session.commit()
    submit_prediction(STUDENT, dogodek.id, "DA", 200, cas=CAS)
    return dogodek.id


def izid(dogodek_id, rezultat="DA", cas=PO_ROKU):
    podatki = {"result": rezultat, "result_source": "ARSO"}
    return set_result(dogodek_id, podatki, cas=cas)


def napaka(koda, funkcija, *argumenti, **moznosti):
    with pytest.raises(EventError) as e:
        funkcija(*argumenti, **moznosti)
    assert e.value.status_code == koda


def test_vnos_in_popravek_izida(dogodek_id):
    dogodek = izid(dogodek_id, "DA")
    assert (dogodek.status, dogodek.result) == ("closed", "DA")
    assert stanje_tock(STUDENT, CAS) == 1200
    assert izid(dogodek_id, "NE").result == "NE"
    assert stanje_tock(STUDENT, CAS) == 800


def test_razveljavitev_povrne_tocke(dogodek_id):
    assert stanje_tock(STUDENT, CAS) == 800
    dogodek = cancel_event(dogodek_id)
    assert (dogodek.status, dogodek.result) == ("cancelled", None)
    assert stanje_tock(STUDENT, CAS) == 1000
    napaka(409, izid, dogodek_id)
    napaka(409, cancel_event, dogodek_id)


def test_zakljucenega_ni_mogoce_razveljaviti(dogodek_id):
    izid(dogodek_id)
    napaka(409, cancel_event, dogodek_id)


def test_izid_pred_rokom(dogodek_id):
    napaka(409, izid, dogodek_id, cas=CAS)


@pytest.mark.parametrize("podatki", [
    None, {}, {"result": "DA"}, {"result": "MOGOCE", "result_source": "ARSO"},
    {"result": "DA", "result_source": "  "},
])
def test_neveljaven_izid(dogodek_id, podatki):
    napaka(400, set_result, dogodek_id, podatki, cas=PO_ROKU)


def test_neznan_dogodek():
    napaka(404, izid, 999)
    napaka(404, cancel_event, 999)
