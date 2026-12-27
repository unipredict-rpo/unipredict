import pytest

from app import create_app
from app.database import db
from app.models import Category, Event, Prediction, User, VLOGA_ADMIN
from app.services.events import EventError, create_event, delete_event, update_event

PODATKI = {
    "question": "Ali bo snežilo?", "criterion": "ARSO", "category_id": 1,
    "deadline": "2099-01-01T12:00:00Z", "starts_at": "2099-01-01T13:00:00Z",
}


@pytest.fixture(autouse=True)
def app():
    app = create_app("sqlite://")
    with app.app_context():
        db.create_all()
        db.session.add(Category(id=1, name="Vreme"))
        db.session.add(User(id=1, email="admin@unipredict.local", username="admin",
                            password_hash="x", role=VLOGA_ADMIN))
        db.session.commit()
        yield app


def napaka(koda, funkcija, *argumenti):
    with pytest.raises(EventError) as e:
        funkcija(*argumenti)
    assert e.value.status_code == koda


def test_ustvari_uredi_izbrisi():
    dogodek_id = create_event(PODATKI, 1).id
    assert update_event(dogodek_id, {"question": "Ali bo deževalo?"}).question == "Ali bo deževalo?"
    delete_event(dogodek_id)
    assert db.session.get(Event, dogodek_id) is None
    napaka(404, delete_event, dogodek_id)


@pytest.mark.parametrize("sprememba", [
    {"question": ""}, {"category_id": 99}, {"deadline": "2099-01-01T14:00:00Z"},
    {"deadline": "2000-01-01T00:00:00Z"}, {"starts_at": "jutri"}, {"status": "closed"},
])
def test_neveljavni_podatki(sprememba):
    napaka(400, create_event, {**PODATKI, **sprememba}, 1)


def test_po_prvi_napovedi():
    dogodek_id = create_event(PODATKI, 1).id
    db.session.add(Prediction(user_id=1, event_id=dogodek_id, answer="DA", stake=50))
    db.session.commit()
    napaka(409, update_event, dogodek_id, {"question": "Drugo?"})
    napaka(409, update_event, dogodek_id, {"deadline": "2099-01-01T11:00:00Z"})
    napaka(409, update_event, dogodek_id, {"starts_at": "2099-01-01T14:00:00Z"})
    napaka(409, delete_event, dogodek_id)
    assert update_event(dogodek_id, {"criterion": "Uradni ARSO"}).criterion == "Uradni ARSO"