from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.database import db
from app.models import Category, Faculty, Event, Prediction, User, VLOGA_ADMIN, VLOGA_STUDENT
from app.services.predictions import PredictionError, submit_prediction

CAS = datetime(2027, 1, 6, 12, tzinfo=timezone.utc)  # sreda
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


def dogodek(rok=CAS + timedelta(days=1), status="open"):
    event = Event(question="Ali bo snežilo?", criterion="ARSO", category_id=1,
                  deadline=rok, starts_at=rok, status=status, created_by=ADMIN,
                  result="DA" if status == "closed" else None)
    db.session.add(event)
    db.session.commit()
    return event.id


def oddaj(event_id, stake=100, answer="DA", user_id=STUDENT):
    return submit_prediction(user_id, event_id, answer, stake, cas=CAS)


def zavrnjeno(koda, *argumenti, **moznosti):
    with pytest.raises(PredictionError) as e:
        oddaj(*argumenti, **moznosti)
    assert e.value.status_code == koda


def test_uspesna_oddaja():
    assert oddaj(dogodek()).stake == 100


def test_ponovna_oddaja_ne_spremeni_napovedi():
    event_id = dogodek()
    oddaj(event_id)
    zavrnjeno(409, event_id, stake=200, answer="NE")
    napoved = db.session.scalar(db.select(Prediction))
    assert (napoved.answer, napoved.stake) == ("DA", 100)


@pytest.mark.parametrize("stake", [0, 49, 75, 550, "100", 100.0, True])
def test_neveljaven_zastavek(stake):
    zavrnjeno(400, dogodek(), stake=stake)


def test_neveljaven_odgovor():
    zavrnjeno(400, dogodek(), answer="MOGOCE")


@pytest.mark.parametrize("moznosti", [
    {"rok": CAS}, {"rok": CAS -
                   timedelta(hours=1)}, {"rok": CAS + timedelta(days=7)},
    {"status": "closed"}, {"status": "cancelled"},
])
def test_dogodek_ni_na_voljo(moznosti):
    zavrnjeno(409, dogodek(**moznosti))


def test_premalo_tock():
    oddaj(dogodek(), stake=500)
    oddaj(dogodek(), stake=450)
    zavrnjeno(409, dogodek(), stake=100)
    assert oddaj(dogodek(), stake=50).stake == 50


def test_admin_in_neznan_dogodek():
    zavrnjeno(403, dogodek(), user_id=ADMIN)
    zavrnjeno(404, 999)
