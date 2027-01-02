
"""Testi API-ja za prikaz in urejanje profila."""

import pytest
from werkzeug.security import generate_password_hash, check_password_hash

from app import create_app
from app.database import db
from app.models import Faculty, User


GESLO = "TestnoGesloZaUniPredict123"
NOVO_GESLO = "NovoTestnoGeslo123456"
POT = "/api/profile"


@pytest.fixture
def app():
    app = create_app("sqlite://")
    app.config.update(
        TESTING=True,
        SECRET_KEY="samo-za-testiranje"
    )

    with app.app_context():
        db.create_all()

        db.session.add(
            Faculty(
                id=1,
                name="Testna fakulteta",
                short_name="TF"
            )
        )

        db.session.commit()

        geslo = generate_password_hash(GESLO)

        db.session.add_all([
            User(
                id=1,
                email="admin@example.com",
                username="admin",
                password_hash=geslo,
                role="admin"
            ),
            User(
                id=2,
                email="student@example.com",
                username="student",
                password_hash=geslo,
                role="student",
                faculty_id=1
            ),
            User(
                id=3,
                email="drugi@example.com",
                username="drugi",
                password_hash=geslo,
                role="student",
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


def zahteva(client, metoda, pot, podatki=None):
    token = client.get(
        "/api/auth/csrf"
    ).get_json()["csrf_token"]

    return client.open(
        pot,
        method=metoda,
        json=podatki,
        headers={"X-CSRFToken": token}
    )


def prijava(client, email, geslo=GESLO):
    return zahteva(
        client,
        "POST",
        "/api/auth/login",
        {
            "email": email,
            "password": geslo
        }
    )


def test_profil_studenta(client):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = client.get(POT)

    assert response.status_code == 200

    assert response.get_json() == {
        "id": 2,
        "username": "student",
        "email": "student@example.com",
        "role": "student",
        "faculty_id": 1
    }


def test_profil_administratorja(client):
    assert prijava(
        client, "admin@example.com"
    ).status_code == 200

    response = client.get(POT)

    assert response.status_code == 200

    podatki = response.get_json()

    assert podatki["id"] == 1
    assert podatki["role"] == "admin"
    assert podatki["faculty_id"] is None


def test_profil_gosta(client):
    response = client.get(POT)

    assert response.status_code == 401
    assert "error" in response.get_json()


def test_urejanje_gosta(client):
    response = zahteva(
        client, "PATCH", POT,
        {"username": "novi"}
    )

    assert response.status_code == 401


def test_sprememba_vzdevka(app, client):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = zahteva(
        client, "PATCH", POT,
        {"username": "  Novi_Student  "}
    )

    assert response.status_code == 200
    assert response.get_json()["username"] == "novi_student"

    podatki = client.get(POT).get_json()

    assert podatki["username"] == "novi_student"

    with app.app_context():
        uporabnik = db.session.get(User, 2)

        assert uporabnik.username == "novi_student"


def test_sprememba_gesla(app, client):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = zahteva(
        client, "PATCH", POT,
        {
            "current_password": GESLO,
            "new_password": NOVO_GESLO
        }
    )

    assert response.status_code == 200

    with app.app_context():
        uporabnik = db.session.get(User, 2)

        assert check_password_hash(
            uporabnik.password_hash, NOVO_GESLO
        )

        assert not check_password_hash(
            uporabnik.password_hash, GESLO
        )

    novi_client = app.test_client()

    assert prijava(
        novi_client, "student@example.com", GESLO
    ).status_code == 401

    assert prijava(
        novi_client, "student@example.com", NOVO_GESLO
    ).status_code == 200


def test_sprememba_vzdevka_in_gesla(app, client):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = zahteva(
        client, "PATCH", POT,
        {
            "username": "novi",
            "current_password": GESLO,
            "new_password": NOVO_GESLO
        }
    )

    assert response.status_code == 200
    assert response.get_json()["username"] == "novi"

    with app.app_context():
        uporabnik = db.session.get(User, 2)

        assert uporabnik.username == "novi"

        assert check_password_hash(
            uporabnik.password_hash, NOVO_GESLO
        )


def test_napacno_trenutno_geslo(app, client):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = zahteva(
        client, "PATCH", POT,
        {
            "username": "novi",
            "current_password": "napacno",
            "new_password": NOVO_GESLO
        }
    )

    assert response.status_code == 400

    with app.app_context():
        uporabnik = db.session.get(User, 2)

        assert uporabnik.username == "student"

        assert check_password_hash(
            uporabnik.password_hash, GESLO
        )


@pytest.mark.parametrize("podatki", [
    {},
    {"username": "ab"},
    {"username": "a" * 21},
    {"username": "ime priimek"},
    {"current_password": GESLO, "new_password": "kratko"},
    {"new_password": NOVO_GESLO}
])
def test_neveljavni_podatki(client, podatki):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = zahteva(
        client, "PATCH", POT, podatki
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_zaseden_vzdevek(client):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = zahteva(
        client, "PATCH", POT,
        {"username": "drugi"}
    )

    assert response.status_code == 409


@pytest.mark.parametrize("podatki", [
    {"role": "admin"},
    {"id": 3},
    {"email": "nov@example.com"},
    {"faculty_id": 2}
])
def test_nedovoljena_polja(client, podatki):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = zahteva(
        client, "PATCH", POT, podatki
    )

    assert response.status_code == 400


def test_brez_csrf(client):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = client.patch(
        POT,
        json={"username": "novi"}
    )

    assert response.status_code == 400


def test_geslo_ni_v_odgovoru(client):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = client.get(POT)

    assert response.status_code == 200

    podatki = response.get_json()

    assert "password" not in podatki
    assert "password_hash" not in podatki

    response = zahteva(
        client, "PATCH", POT,
        {
            "current_password": GESLO,
            "new_password": NOVO_GESLO
        }
    )

    assert response.status_code == 200

    podatki = response.get_json()

    assert "password" not in podatki
    assert "password_hash" not in podatki
    assert "current_password" not in podatki
    assert "new_password" not in podatki


def test_urejanje_profila_administratorja(client):
    assert prijava(
        client, "admin@example.com"
    ).status_code == 200

    response = zahteva(
        client, "PATCH", POT,
        {"username": "novi_admin"}
    )

    assert response.status_code == 200
    assert response.get_json()["username"] == "novi_admin"
    assert response.get_json()["role"] == "admin"


def test_zasebnost_profila(app, client):
    assert prijava(
        client, "student@example.com"
    ).status_code == 200

    response = client.get(POT + "?user_id=3")

    assert response.status_code == 200
    assert response.get_json()["id"] == 2

    response = zahteva(
        client, "PATCH", POT + "?user_id=3",
        {"username": "novi"}
    )

    assert response.status_code == 200
    assert response.get_json()["id"] == 2

    with app.app_context():
        prvi = db.session.get(User, 2)
        drugi = db.session.get(User, 3)

        assert prvi.username == "novi"
        assert drugi.username == "drugi"
