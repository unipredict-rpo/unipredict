
"""Testi API-ja za lestvici študentov in fakultet."""

from datetime import datetime, timedelta, timezone

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.database import db
from app.models import Faculty, Category, User, Event, Prediction
from app.services.scoring import meje_tedna, meje_sezone


GESLO = "TestnoGesloZaUniPredict123"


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
            Faculty(id=2, name="Druga fakulteta", short_name="DF"),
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

        for indeks in range(2, 6):
            db.session.add(
                User(
                    id=indeks,
                    email=f"student{indeks}@example.com",
                    username=f"student{indeks}",
                    password_hash=geslo,
                    role="student",
                    faculty_id=1 if indeks < 5 else 2
                )
            )

        db.session.commit()

        zdaj = datetime.now(timezone.utc)
        zacetek, _ = meje_tedna(zdaj)
        rok = zacetek + (zdaj - zacetek) / 2

        dogodek = Event(
            question="Ali bo fakulteta odprta?",
            criterion="Uradno obvestilo fakultete.",
            category_id=1,
            created_by=1,
            deadline=rok,
            starts_at=rok + timedelta(hours=1),
            created_at=rok - timedelta(days=1),
            status="closed",
            result="DA",
            result_source="Testni vir"
        )

        db.session.add(dogodek)
        db.session.flush()

        napovedi = [
            (2, "DA", 300),
            (3, "DA", 200),
            (4, "NE", 200),
            (5, "DA", 500)
        ]

        for user_id, answer, stake in napovedi:
            db.session.add(
                Prediction(
                    user_id=user_id,
                    event_id=dogodek.id,
                    answer=answer,
                    stake=stake,
                    created_at=rok - timedelta(hours=1)
                )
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
    token = client.get("/api/auth/csrf").get_json()["csrf_token"]

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": GESLO
        },
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 200


def test_tedenska_lestvica(client):
    prijava(client, "student2@example.com")

    response = client.get(
        "/api/leaderboards/students?period=week"
    )

    assert response.status_code == 200

    podatki = response.get_json()

    assert len(podatki) == 4

    assert [s["user_id"] for s in podatki] == [
        5, 2, 3, 4
    ]

    assert [s["rank"] for s in podatki] == [
        1, 2, 3, 4
    ]

    assert [s["points"] for s in podatki] == [
        1500, 1300, 1200, 800
    ]

    assert [s["profit"] for s in podatki] == [
        500, 300, 200, -200
    ]


def test_sezonska_lestvica(app, client):
    prijava(client, "student2@example.com")

    response = client.get(
        "/api/leaderboards/students?period=season"
    )

    assert response.status_code == 200

    podatki = response.get_json()

    with app.app_context():
        _, _, tedni = meje_sezone(
            datetime.now(timezone.utc)
        )

    assert len(podatki) == 4
    assert podatki[0]["user_id"] == 5
    assert podatki[0]["profit"] == 500
    assert podatki[0]["points"] == tedni * 1000 + 500


def test_privzeto_obdobje(client):
    prijava(client, "student2@example.com")

    privzeto = client.get(
        "/api/leaderboards/students"
    )

    tedensko = client.get(
        "/api/leaderboards/students?period=week"
    )

    assert privzeto.status_code == 200
    assert tedensko.status_code == 200
    assert privzeto.get_json() == tedensko.get_json()


@pytest.mark.parametrize("period", [
    "month",
    "abc",
    ""
])
def test_neveljavno_obdobje(client, period):
    prijava(client, "student2@example.com")

    response = client.get(
        f"/api/leaderboards/students?period={period}"
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_podatki_studenta(client):
    prijava(client, "student2@example.com")

    response = client.get(
        "/api/leaderboards/students"
    )

    assert response.status_code == 200

    podatki = response.get_json()

    student = next(
        s for s in podatki if s["user_id"] == 2
    )

    assert student["username"] == "student2"
    assert student["faculty_id"] == 1
    assert student["faculty_name"] == "Testna fakulteta"
    assert student["faculty_short_name"] == "TF"

    assert "password_hash" not in student
    assert "email" not in student


def test_lestvica_fakultet(client):
    prijava(client, "student2@example.com")

    response = client.get(
        "/api/leaderboards/faculties"
    )

    assert response.status_code == 200

    podatki = response.get_json()

    assert len(podatki) == 1

    fakulteta = podatki[0]

    assert fakulteta["rank"] == 1
    assert fakulteta["faculty_id"] == 1
    assert fakulteta["faculty_name"] == "Testna fakulteta"
    assert fakulteta["faculty_short_name"] == "TF"
    assert fakulteta["active_students"] == 3
    assert fakulteta["average_profit"] == 100.0


def test_prazna_lestvica_fakultet(app, client):
    with app.app_context():
        db.session.query(Prediction).delete()
        db.session.commit()

    prijava(client, "student2@example.com")

    response = client.get(
        "/api/leaderboards/faculties"
    )

    assert response.status_code == 200
    assert response.get_json() == []


@pytest.mark.parametrize("pot", [
    "/api/leaderboards/students",
    "/api/leaderboards/faculties"
])
def test_dostop_gosta(client, pot):
    response = client.get(pot)

    assert response.status_code == 401
    assert "error" in response.get_json()


@pytest.mark.parametrize("pot", [
    "/api/leaderboards/students",
    "/api/leaderboards/faculties"
])
def test_dostop_administratorja(client, pot):
    prijava(client, "admin@example.com")

    response = client.get(pot)

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)


@pytest.mark.parametrize("pot", [
    "/api/leaderboards/students",
    "/api/leaderboards/faculties"
])
def test_dostop_studenta(client, pot):
    prijava(client, "student2@example.com")

    response = client.get(pot)

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)
