"""Integracijski testi spletne strani, API-ja in podatkovne baze."""

import re
from datetime import datetime, timedelta, timezone

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.database import db
from app.models import Faculty, Category, User, Prediction
from app.models import VLOGA_ADMIN, VLOGA_STUDENT
from app.services.scoring import meje_tedna


GESLO = "TestnoGesloZaUniPredict123"
VPRASANJE = "Ali bo integracijski test uspesen?"
KRITERIJ = "Testiranje povezave strani in API-ja."


@pytest.fixture
def app():
    app = create_app("sqlite://")
    app.config.update(
        TESTING=True,
        SECRET_KEY="samo-za-testiranje"
    )

    with app.app_context():
        db.create_all()

        db.session.add_all([
            Faculty(id=1, name="Testna fakulteta", short_name="TF"),
            Category(id=1, name="Fakulteta")
        ])

        db.session.commit()

        geslo = generate_password_hash(GESLO)

        db.session.add_all([
            User(
                id=1,
                email="admin@example.com",
                username="admin",
                password_hash=geslo,
                role=VLOGA_ADMIN
            ),
            User(
                id=2,
                email="student@example.com",
                username="student",
                password_hash=geslo,
                role=VLOGA_STUDENT,
                faculty_id=1
            ),
            User(
                id=3,
                email="student2@example.com",
                username="student2",
                password_hash=geslo,
                role=VLOGA_STUDENT,
                faculty_id=1
            )
        ])

        db.session.commit()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def zahteva(client, metoda, pot, data=None):
    token = client.get("/api/auth/csrf").get_json()["csrf_token"]

    return client.open(
        pot,
        method=metoda,
        json=data,
        headers={"X-CSRFToken": token}
    )


def prijava(client, email):
    response = zahteva(
        client, "POST", "/api/auth/login",
        {"email": email, "password": GESLO}
    )

    assert response.status_code == 200


def element(stran, element_id):
    rezultat = re.search(
        rf'<[a-zA-Z][\w-]*\b[^>]*\bid="{re.escape(element_id)}"[^>]*>',
        stran
    )

    assert rezultat is not None, f"Manjka element {element_id}"

    return rezultat.group(0)


def je_skrit(stran, element_id):
    return re.search(
        r'\s+hidden(?:\s|=|>)',
        element(stran, element_id)
    ) is not None


def podatki_dogodka(client, dogodek):
    response = client.get(f"/api/events/{dogodek}")

    assert response.status_code == 200

    return response.get_json()


def preveri_napoved(podatki, uporabnik, odgovor, vlozek, stanje):
    napoved = podatki["my_prediction"]

    assert napoved is not None
    assert napoved["user_id"] == uporabnik
    assert napoved["answer"] == odgovor
    assert napoved["stake"] == vlozek
    assert napoved["event_id"] == podatki["id"]
    assert podatki["balance"] == stanje


@pytest.fixture
def dogodek(app):
    admin = app.test_client()
    prijava(admin, "admin@example.com")

    zdaj = datetime.now(timezone.utc)
    _, konec = meje_tedna(zdaj)

    rok = zdaj + (konec - zdaj) / 2
    zacetek = rok + timedelta(hours=2)

    response = zahteva(admin, "POST", "/api/events", {
        "question": VPRASANJE,
        "criterion": KRITERIJ,
        "category_id": 1,
        "deadline": rok.isoformat().replace("+00:00", "Z"),
        "starts_at": zacetek.isoformat().replace("+00:00", "Z")
    })

    assert response.status_code == 201

    return response.get_json()["id"]


def test_prikaz_dejanskega_dogodka(client, dogodek):
    response = client.get("/")

    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert "predictions.js" in stran
    assert 'id="featured-event"' in stran
    assert 'id="events-loading"' in stran

    response = client.get("/api/events")

    assert response.status_code == 200

    dogodki = response.get_json()

    assert len(dogodki) == 1

    podatki = dogodki[0]

    assert podatki["id"] == dogodek
    assert podatki["question"] == VPRASANJE
    assert podatki["criterion"] == KRITERIJ
    assert podatki["category_name"] == "Fakulteta"
    assert podatki["count"] == 0
    assert podatki["yes_percent"] is None
    assert podatki["state"] == "open"
    assert podatki["my_prediction"] is None

    response = client.get(f"/dogodki/{dogodek}")

    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert f'data-event-id="{dogodek}"' in stran
    assert 'id="event-title"' in stran
    assert 'id="event-criterion"' in stran
    assert "event-detail.js" in stran
    assert "Še ni oddanih napovedi." in stran

    assert je_skrit(stran, "event-header")
    assert je_skrit(stran, "event-content")

    podatki = podatki_dogodka(client, dogodek)

    assert podatki["question"] == VPRASANJE
    assert podatki["criterion"] == KRITERIJ
    assert podatki["count"] == 0
    assert podatki["yes_percent"] is None
    assert podatki["my_prediction"] is None


def test_gost_in_student(client, dogodek):
    pot = f"/dogodki/{dogodek}"

    response = client.get(pot)

    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert "Za oddajo napovedi se prijavi." in stran
    assert 'data-guest="true"' in stran
    assert 'id="event-prediction-form"' not in stran

    podatki = podatki_dogodka(client, dogodek)

    assert podatki["my_prediction"] is None
    assert podatki["balance"] is None

    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "DA", "stake": 200}
    )

    assert response.status_code == 401

    prijava(client, "student@example.com")

    response = client.get(pot)

    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert 'id="event-prediction-form"' in stran
    assert f'data-event-id="{dogodek}"' in stran
    assert 'data-preview="false"' in stran
    assert 'data-guest="false"' in stran
    assert je_skrit(stran, "event-prediction-form")

    vlozek = element(stran, "event-stake")

    assert 'min="50"' in vlozek
    assert 'max="500"' in vlozek
    assert 'step="50"' in vlozek

    podatki = podatki_dogodka(client, dogodek)

    assert podatki["balance"] == 1000
    assert podatki["my_prediction"] is None
    assert podatki["state"] == "open"


def test_oddaja_in_prikaz_napovedi(app, client, dogodek):
    prijava(client, "student@example.com")

    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "DA", "stake": 200}
    )

    assert response.status_code == 200
    assert response.get_json()["balance"] == 800

    response = client.get(f"/dogodki/{dogodek}")

    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert 'id="event-existing-prediction"' in stran
    assert 'id="existing-answer"' in stran
    assert 'id="existing-stake"' in stran
    assert je_skrit(stran, "event-prediction-form")

    podatki = podatki_dogodka(client, dogodek)

    preveri_napoved(podatki, 2, "DA", 200, 800)

    assert podatki["count"] == 1
    assert podatki["yes_percent"] == 100

    response = client.get("/api/events")

    assert response.status_code == 200

    dogodki = response.get_json()

    assert dogodki[0]["my_prediction"]["answer"] == "DA"
    assert dogodki[0]["my_prediction"]["stake"] == 200

    response = client.get("/api/profile/statistics")

    assert response.status_code == 200

    statistika = response.get_json()

    assert statistika["available_points"] == 800
    assert statistika["total_predictions"] == 1
    assert statistika["overall"]["pending_predictions"] == 1
    assert len(statistika["history"]) == 1

    zgodovina = statistika["history"][0]

    assert zgodovina["event_id"] == dogodek
    assert zgodovina["answer"] == "DA"
    assert zgodovina["stake"] == 200
    assert zgodovina["status"] == "pending"
    assert zgodovina["state"] == "open"
    assert zgodovina["category"] == "Fakulteta"

    with app.app_context():
        napoved = db.session.scalar(
            db.select(Prediction).filter_by(
                user_id=2,
                event_id=dogodek
            )
        )

        assert napoved is not None
        assert napoved.answer == "DA"
        assert napoved.stake == 200


def test_locene_napovedi_uporabnikov(app, client, dogodek):
    prijava(client, "student@example.com")

    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "DA", "stake": 200}
    )

    assert response.status_code == 200

    drugi = app.test_client()
    prijava(drugi, "student2@example.com")

    response = drugi.get(f"/dogodki/{dogodek}")

    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert 'id="event-prediction-form"' in stran
    assert je_skrit(stran, "event-existing-prediction")

    podatki = podatki_dogodka(drugi, dogodek)

    assert podatki["balance"] == 1000
    assert podatki["my_prediction"] is None
    assert podatki["count"] == 1

    response = zahteva(
        drugi, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "NE", "stake": 100}
    )

    assert response.status_code == 200
    assert response.get_json()["balance"] == 900

    prvi_podatki = podatki_dogodka(client, dogodek)
    drugi_podatki = podatki_dogodka(drugi, dogodek)

    preveri_napoved(prvi_podatki, 2, "DA", 200, 800)
    preveri_napoved(drugi_podatki, 3, "NE", 100, 900)

    assert prvi_podatki["yes_percent"] == 50
    assert drugi_podatki["yes_percent"] == 50
    assert prvi_podatki["count"] == 2
    assert drugi_podatki["count"] == 2

    prva_statistika = client.get(
        "/api/profile/statistics"
    ).get_json()

    druga_statistika = drugi.get(
        "/api/profile/statistics"
    ).get_json()

    assert prva_statistika["available_points"] == 800
    assert druga_statistika["available_points"] == 900

    assert len(prva_statistika["history"]) == 1
    assert len(druga_statistika["history"]) == 1

    assert prva_statistika["history"][0]["answer"] == "DA"
    assert druga_statistika["history"][0]["answer"] == "NE"

    gost = app.test_client()

    podatki = podatki_dogodka(gost, dogodek)

    assert podatki["my_prediction"] is None
    assert podatki["balance"] is None
    assert podatki["count"] == 2
    assert podatki["yes_percent"] == 50

    with app.app_context():
        napovedi = db.session.scalars(
            db.select(Prediction).filter_by(
                event_id=dogodek
            )
        ).all()

        assert len(napovedi) == 2
        assert {napoved.user_id for napoved in napovedi} == {2, 3}


def test_ponovna_oddaja_napovedi(app, client, dogodek):
    prijava(client, "student@example.com")

    pot = f"/api/events/{dogodek}/prediction"

    response = zahteva(
        client, "PUT", pot,
        {"answer": "DA", "stake": 200}
    )

    assert response.status_code == 200

    response = zahteva(
        client, "PUT", pot,
        {"answer": "NE", "stake": 100}
    )

    assert response.status_code == 409

    response = client.get(f"/dogodki/{dogodek}")

    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert je_skrit(stran, "event-prediction-form")

    podatki = podatki_dogodka(client, dogodek)

    preveri_napoved(podatki, 2, "DA", 200, 800)

    assert podatki["count"] == 1
    assert podatki["yes_percent"] == 100

    response = client.get("/api/profile/statistics")

    assert response.status_code == 200

    statistika = response.get_json()

    assert statistika["available_points"] == 800
    assert statistika["total_predictions"] == 1

    with app.app_context():
        napovedi = db.session.scalars(
            db.select(Prediction).filter_by(
                user_id=2,
                event_id=dogodek
            )
        ).all()

        assert len(napovedi) == 1
        assert napovedi[0].answer == "DA"
        assert napovedi[0].stake == 200