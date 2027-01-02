
"""Testi API-ja za statistiko in zgodovino napovedi."""

from datetime import datetime, timedelta, timezone

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.database import db
from app.models import Faculty, Category, User, Event, Prediction
from app.services.scoring import meje_tedna, meje_sezone


GESLO = "TestnoGesloZaUniPredict123"
POT = "/api/profile/statistics"


@pytest.fixture
def app():
    app = create_app("sqlite://")
    app.config.update(
        TESTING=True,
        SECRET_KEY="samo-za-testiranje",
        SEASON_START="2026-12-21"
    )

    with app.app_context():
        db.create_all()

        db.session.add_all([
            Faculty(
                id=1,
                name="Testna fakulteta",
                short_name="TF"
            ),
            Category(id=1, name="Fakulteta")
        ])

        db.session.commit()

        geslo = generate_password_hash(GESLO)

        db.session.add(
            User(
                id=1,
                email="admin@example.com",
                username="admin",
                password_hash=geslo,
                role="admin"
            )
        )

        for indeks in range(2, 5):
            db.session.add(
                User(
                    id=indeks,
                    email=f"student{indeks}@example.com",
                    username=f"student{indeks}",
                    password_hash=geslo,
                    role="student",
                    faculty_id=1
                )
            )

        db.session.commit()

        zdaj = datetime.now(timezone.utc)
        zacetek, konec = meje_tedna(zdaj)

        pretekli_rok = zacetek + (zdaj - zacetek) / 2
        prihodnji_rok = zdaj + (konec - zdaj) / 2

        def dodaj_napoved(
            user_id, answer, stake, status, result, rok
        ):
            dogodek = Event(
                question="Testno vprasanje",
                criterion="Testni kriterij",
                category_id=1,
                created_by=1,
                deadline=rok,
                starts_at=rok + timedelta(hours=1),
                created_at=rok - timedelta(days=2),
                status=status,
                result=result,
                result_source=(
                    "Testni vir"
                    if result is not None
                    else None
                )
            )

            db.session.add(dogodek)
            db.session.flush()

            napoved = Prediction(
                user_id=user_id,
                event_id=dogodek.id,
                answer=answer,
                stake=stake,
                created_at=min(
                    rok - timedelta(hours=1),
                    zdaj - timedelta(minutes=1)
                )
            )

            db.session.add(napoved)
            db.session.flush()

        dodaj_napoved(
            2, "DA", 300, "closed", "DA", pretekli_rok
        )

        dodaj_napoved(
            2, "NE", 100, "closed", "DA", pretekli_rok
        )

        dodaj_napoved(
            2, "DA", 200, "open", None, prihodnji_rok
        )

        dodaj_napoved(
            2, "NE", 150, "cancelled", None, pretekli_rok
        )

        dodaj_napoved(
            3, "DA", 500, "closed", "NE", pretekli_rok
        )

        db.session.commit()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def prijava(client, email):
    token = client.get(
        "/api/auth/csrf"
    ).get_json()["csrf_token"]

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": GESLO
        },
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 200


def test_dostop_studenta(client):
    prijava(client, "student2@example.com")

    response = client.get(POT)

    assert response.status_code == 200
    assert response.is_json
    assert response.get_json()["user_id"] == 2


def test_dostop_gosta(client):
    response = client.get(POT)

    assert response.status_code == 401
    assert "error" in response.get_json()


def test_dostop_administratorja(client):
    prijava(client, "admin@example.com")

    response = client.get(POT)

    assert response.status_code == 403
    assert "error" in response.get_json()


def test_struktura_odgovora(client):
    prijava(client, "student2@example.com")

    response = client.get(POT)

    assert response.status_code == 200

    podatki = response.get_json()

    assert set(podatki) == {
        "user_id",
        "available_points",
        "total_predictions",
        "success_percent",
        "overall",
        "week",
        "season",
        "weekly_history",
        "history"
    }


def test_razpolozljive_tocke(client):
    prijava(client, "student2@example.com")

    response = client.get(POT)

    assert response.status_code == 200

    podatki = response.get_json()

    assert podatki["available_points"] == 1000
    assert podatki["week"]["available_points"] == 1000
    assert podatki["week"]["points"] == 1200
    assert podatki["week"]["profit"] == 200


def test_uspesnost_napovedi(client):
    prijava(client, "student2@example.com")

    response = client.get(POT)

    assert response.status_code == 200

    podatki = response.get_json()
    statistika = podatki["overall"]

    assert podatki["total_predictions"] == 4
    assert podatki["success_percent"] == 50.0

    assert statistika["correct_predictions"] == 1
    assert statistika["incorrect_predictions"] == 1
    assert statistika["pending_predictions"] == 1
    assert statistika["cancelled_predictions"] == 1
    assert statistika["resolved_predictions"] == 2
    assert statistika["profit"] == 200


def test_sezonska_statistika(app, client):
    prijava(client, "student2@example.com")

    response = client.get(POT)

    assert response.status_code == 200

    podatki = response.get_json()

    with app.app_context():
        _, _, tedni = meje_sezone(
            datetime.now(timezone.utc)
        )

    assert podatki["season"]["points"] == tedni * 1000 + 200
    assert podatki["season"]["profit"] == 200
    assert podatki["season"]["total_predictions"] == 4
    assert podatki["season"]["rank"] == 1


def test_zgodovina_napovedi(client):
    prijava(client, "student2@example.com")

    response = client.get(POT)

    assert response.status_code == 200

    zgodovina = response.get_json()["history"]

    assert len(zgodovina) == 4

    zapisi = {
        zapis["status"]: zapis
        for zapis in zgodovina
    }

    assert zapisi["correct"]["profit"] == 300
    assert zapisi["incorrect"]["profit"] == -100
    assert zapisi["pending"]["balance_change"] == -200
    assert zapisi["cancelled"]["balance_change"] == 0

    assert zapisi["correct"]["answer"] == "DA"
    assert zapisi["correct"]["result"] == "DA"
    assert zapisi["correct"]["stake"] == 300


def test_datumi_utc(client):
    prijava(client, "student2@example.com")

    response = client.get(POT)

    assert response.status_code == 200

    podatki = response.get_json()

    for zapis in podatki["history"]:
        assert zapis["created_at"].endswith("Z")
        assert zapis["deadline"].endswith("Z")

    for teden in podatki["weekly_history"]:
        assert teden["start"].endswith("Z")
        assert teden["end"].endswith("Z")


def test_zgodovina_tednov(client):
    prijava(client, "student2@example.com")

    response = client.get(POT)

    assert response.status_code == 200

    tedni = response.get_json()["weekly_history"]

    assert len(tedni) >= 1
    assert tedni[-1]["available_points"] == 1000
    assert tedni[-1]["points"] == 1200
    assert tedni[-1]["profit"] == 200


def test_student_brez_napovedi(client):
    prijava(client, "student4@example.com")

    response = client.get(POT)

    assert response.status_code == 200

    podatki = response.get_json()

    assert podatki["user_id"] == 4
    assert podatki["available_points"] == 1000
    assert podatki["total_predictions"] == 0
    assert podatki["success_percent"] is None
    assert podatki["history"] == []


def test_locevanje_uporabnikov(app):
    prvi = app.test_client()
    drugi = app.test_client()

    prijava(prvi, "student2@example.com")
    prijava(drugi, "student3@example.com")

    odgovor_prvi = prvi.get(POT)
    odgovor_drugi = drugi.get(POT)

    assert odgovor_prvi.status_code == 200
    assert odgovor_drugi.status_code == 200

    podatki_prvi = odgovor_prvi.get_json()
    podatki_drugi = odgovor_drugi.get_json()

    assert podatki_prvi["user_id"] == 2
    assert podatki_prvi["total_predictions"] == 4
    assert podatki_prvi["available_points"] == 1000

    assert podatki_drugi["user_id"] == 3
    assert podatki_drugi["total_predictions"] == 1
    assert podatki_drugi["available_points"] == 500

    ids_prvi = {
        zapis["id"]
        for zapis in podatki_prvi["history"]
    }

    ids_drugi = {
        zapis["id"]
        for zapis in podatki_drugi["history"]
    }

    assert ids_prvi.isdisjoint(ids_drugi)


def test_poskus_dostopa_do_tuje_statistike(client):
    prijava(client, "student2@example.com")

    response = client.get(
        POT + "?user_id=3"
    )

    assert response.status_code == 200

    podatki = response.get_json()

    assert podatki["user_id"] == 2
    assert podatki["total_predictions"] == 4
    assert podatki["available_points"] == 1000
