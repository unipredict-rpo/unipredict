
"""Testi API-ja za izide in razveljavitev dogodkov."""

from datetime import datetime, timedelta, timezone

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.database import db
from app.models import Faculty, Category, User, Event, Prediction
from app.models import VLOGA_ADMIN, VLOGA_STUDENT
from app.services.scoring import meje_tedna


GESLO = "TestnoGesloZaUniPredict123"

IZID = {
    "result": "DA",
    "result_source": "Uradno obvestilo fakultete."
}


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

        db.session.add_all([
            User(
                id=1,
                email="admin@example.com",
                username="admin",
                password_hash=generate_password_hash(GESLO),
                role=VLOGA_ADMIN
            ),
            User(
                id=2,
                email="student@example.com",
                username="student",
                password_hash=generate_password_hash(GESLO),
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


def ustvari_dogodek(app, rok):
    with app.app_context():
        dogodek = Event(
            question="Ali bo fakulteta odprta?",
            criterion="Uradno obvestilo fakultete.",
            category_id=1,
            deadline=rok,
            starts_at=rok + timedelta(hours=1),
            created_by=1,
            status="open"
        )

        db.session.add(dogodek)
        db.session.commit()

        return dogodek.id


@pytest.fixture
def odprt_dogodek(app):
    zdaj = datetime.now(timezone.utc)
    _, konec = meje_tedna(zdaj)

    rok = zdaj + (konec - zdaj) / 2

    return ustvari_dogodek(app, rok)


@pytest.fixture
def potekel_dogodek(app):
    rok = datetime.now(timezone.utc) - timedelta(hours=2)

    return ustvari_dogodek(app, rok)


def test_vnos_izida(client, potekel_dogodek):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "PUT",
        f"/api/events/{potekel_dogodek}/result",
        IZID
    )

    assert response.status_code == 200

    podatki = response.get_json()

    assert podatki["status"] == "closed"
    assert podatki["result"] == "DA"
    assert podatki["result_source"] == IZID["result_source"]

    response = client.get(f"/api/events/{potekel_dogodek}")

    assert response.status_code == 200
    assert response.get_json()["result"] == "DA"


def test_popravek_izida(client, potekel_dogodek):
    prijava(client, "admin@example.com")

    pot = f"/api/events/{potekel_dogodek}/result"

    response = zahteva(client, "PUT", pot, IZID)

    assert response.status_code == 200

    response = zahteva(client, "PUT", pot, {
        "result": "NE",
        "result_source": "Popravljeno uradno obvestilo."
    })

    assert response.status_code == 200
    assert response.get_json()["result"] == "NE"
    assert response.get_json()["status"] == "closed"
    assert response.get_json()["result_source"] == (
        "Popravljeno uradno obvestilo."
    )


def test_izid_pred_rokom(client, odprt_dogodek):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "PUT",
        f"/api/events/{odprt_dogodek}/result",
        IZID
    )

    assert response.status_code == 409
    assert "error" in response.get_json()


@pytest.mark.parametrize("data", [
    {"result": "MOGOCE", "result_source": "Vir"},
    {"result": "DA"},
    {"result": "DA", "result_source": ""},
    {"result": "DA", "result_source": "   "},
    {"result_source": "Vir"},
    {}
])
def test_neveljaven_izid(client, potekel_dogodek, data):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "PUT",
        f"/api/events/{potekel_dogodek}/result",
        data
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_razveljavitev(client, odprt_dogodek):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "POST",
        f"/api/events/{odprt_dogodek}/cancel"
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "cancelled"
    assert response.get_json()["result"] is None

    response = client.get(f"/api/events/{odprt_dogodek}")

    assert response.status_code == 200
    assert response.get_json()["status"] == "cancelled"


def test_ponovna_razveljavitev(client, odprt_dogodek):
    prijava(client, "admin@example.com")

    pot = f"/api/events/{odprt_dogodek}/cancel"

    response = zahteva(client, "POST", pot)

    assert response.status_code == 200

    response = zahteva(client, "POST", pot)

    assert response.status_code == 409


def test_razveljavitev_dogodka_z_izidom(
    client, potekel_dogodek
):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "PUT",
        f"/api/events/{potekel_dogodek}/result",
        IZID
    )

    assert response.status_code == 200

    response = zahteva(
        client, "POST",
        f"/api/events/{potekel_dogodek}/cancel"
    )

    assert response.status_code == 409


def test_izid_razveljavljenega_dogodka(
    client, potekel_dogodek
):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "POST",
        f"/api/events/{potekel_dogodek}/cancel"
    )

    assert response.status_code == 200

    response = zahteva(
        client, "PUT",
        f"/api/events/{potekel_dogodek}/result",
        IZID
    )

    assert response.status_code == 409


@pytest.mark.parametrize("metoda,pot,data", [
    ("PUT", "/api/events/99999/result", IZID),
    ("POST", "/api/events/99999/cancel", None),
    ("PUT", "/api/events/2147483648/result", IZID),
    ("POST", "/api/events/2147483648/cancel", None)
])
def test_neobstojec_dogodek(client, metoda, pot, data):
    prijava(client, "admin@example.com")

    response = zahteva(client, metoda, pot, data)

    assert response.status_code == 404
    assert "error" in response.get_json()


@pytest.mark.parametrize("metoda,koncnica,data", [
    ("PUT", "result", IZID),
    ("POST", "cancel", None)
])
def test_dostop_gosta(
    client, odprt_dogodek, metoda, koncnica, data
):
    response = zahteva(
        client, metoda,
        f"/api/events/{odprt_dogodek}/{koncnica}",
        data
    )

    assert response.status_code == 401


@pytest.mark.parametrize("metoda,koncnica,data", [
    ("PUT", "result", IZID),
    ("POST", "cancel", None)
])
def test_dostop_studenta(
    client, odprt_dogodek, metoda, koncnica, data
):
    prijava(client, "student@example.com")

    response = zahteva(
        client, metoda,
        f"/api/events/{odprt_dogodek}/{koncnica}",
        data
    )

    assert response.status_code == 403


@pytest.mark.parametrize("metoda,koncnica,data", [
    ("PUT", "result", IZID),
    ("POST", "cancel", None)
])
def test_brez_csrf(
    client, odprt_dogodek, metoda, koncnica, data
):
    prijava(client, "admin@example.com")

    response = client.open(
        f"/api/events/{odprt_dogodek}/{koncnica}",
        method=metoda,
        json=data
    )

    assert response.status_code == 400


def test_vracilo_tock(app, odprt_dogodek):
    student = app.test_client()
    admin = app.test_client()

    prijava(student, "student@example.com")
    prijava(admin, "admin@example.com")

    response = zahteva(
        student, "PUT",
        f"/api/events/{odprt_dogodek}/prediction",
        {"answer": "DA", "stake": 200}
    )

    assert response.status_code == 200
    assert response.get_json()["balance"] == 800

    response = zahteva(
        admin, "POST",
        f"/api/events/{odprt_dogodek}/cancel"
    )

    assert response.status_code == 200

    response = student.get(f"/api/events/{odprt_dogodek}")

    assert response.status_code == 200
    assert response.get_json()["balance"] == 1000
    assert response.get_json()["status"] == "cancelled"


def test_preracun_tock_po_izidu(app):
    zdaj = datetime.now(timezone.utc)
    zacetek, _ = meje_tedna(zdaj)

    rok = zacetek + (zdaj - zacetek) / 2

    dogodek = ustvari_dogodek(app, rok)

    with app.app_context():
        db.session.add(
            Prediction(
                user_id=2,
                event_id=dogodek,
                answer="DA",
                stake=200,
                created_at=rok - timedelta(minutes=1)
            )
        )

        db.session.commit()

    student = app.test_client()
    admin = app.test_client()

    prijava(student, "student@example.com")
    prijava(admin, "admin@example.com")

    response = student.get(f"/api/events/{dogodek}")

    assert response.status_code == 200
    assert response.get_json()["balance"] == 800

    response = zahteva(
        admin, "PUT",
        f"/api/events/{dogodek}/result",
        IZID
    )

    assert response.status_code == 200

    response = student.get(f"/api/events/{dogodek}")

    assert response.status_code == 200
    assert response.get_json()["balance"] == 1200

    response = zahteva(
        admin, "PUT",
        f"/api/events/{dogodek}/result",
        {
            "result": "NE",
            "result_source": "Popravljeno obvestilo."
        }
    )

    assert response.status_code == 200

    response = student.get(f"/api/events/{dogodek}")

    assert response.status_code == 200
    assert response.get_json()["balance"] == 800
