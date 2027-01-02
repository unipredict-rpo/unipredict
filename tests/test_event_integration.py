"""Integracijski testi spletne strani, API-ja in podatkovne baze."""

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
        "criterion": "Testiranje povezave strani in API-ja.",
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

    assert VPRASANJE in stran
    assert f"/dogodki/{dogodek}" in stran

    response = client.get(f"/dogodki/{dogodek}")

    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert VPRASANJE in stran
    assert "Testiranje povezave strani in API-ja." in stran
    assert "Še ni oddanih napovedi." in stran


def test_gost_in_student(client, dogodek):
    pot = f"/dogodki/{dogodek}"

    response = client.get(pot)
    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert "Za oddajo napovedi se prijavi." in stran
    assert 'id="event-prediction-form"' not in stran

    prijava(client, "student@example.com")

    response = client.get(pot)
    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert 'id="event-prediction-form"' in stran
    assert 'data-balance="1000"' in stran
    assert f'data-event-id="{dogodek}"' in stran
    assert 'data-preview="false"' in stran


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

    assert "Sodeluješ" in stran
    assert "Tvoja izbira<strong>DA</strong>" in stran
    assert "Vložek<strong>200 TUM</strong>" in stran
    assert "800 TUM" in stran
    assert 'id="event-prediction-form"' not in stran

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
    assert 'data-balance="1000"' in stran
    assert "Tvoja izbira<strong>DA</strong>" not in stran
    assert "Vložek<strong>200 TUM</strong>" not in stran

    response = zahteva(
        drugi, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "NE", "stake": 100}
    )

    assert response.status_code == 200
    assert response.get_json()["balance"] == 900

    prva_stran = client.get(
        f"/dogodki/{dogodek}"
    ).get_data(as_text=True)

    druga_stran = drugi.get(
        f"/dogodki/{dogodek}"
    ).get_data(as_text=True)

    assert "Tvoja izbira<strong>DA</strong>" in prva_stran
    assert "Vložek<strong>200 TUM</strong>" in prva_stran
    assert "800 TUM" in prva_stran

    assert "Tvoja izbira<strong>NE</strong>" in druga_stran
    assert "Vložek<strong>100 TUM</strong>" in druga_stran
    assert "900 TUM" in druga_stran

    podatki = client.get(
        f"/api/events/{dogodek}"
    ).get_json()

    assert podatki["yes_percent"] == 50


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

    assert "Tvoja izbira<strong>DA</strong>" in stran
    assert "Vložek<strong>200 TUM</strong>" in stran
    assert "800 TUM" in stran
    assert 'id="event-prediction-form"' not in stran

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