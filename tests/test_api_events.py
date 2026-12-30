"""Testi API-ja za dogodke in napovedi."""

from datetime import datetime, timezone, timedelta

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.database import db
from app.models import Faculty, Category, User, Event, Prediction
from app.models import VLOGA_ADMIN, VLOGA_STUDENT


GESLO = "TestnoGesloZaUniPredict123"


@pytest.fixture
def app():
    app = create_app("sqlite://")
    app.config.update(TESTING=True, SECRET_KEY="samo-za-testiranje")

    with app.app_context():
        db.create_all()

        db.session.add_all([
            Faculty(id=1, name="Testna fakulteta", short_name="TF"),
            Category(id=1, name="Fakulteta"),
            Category(id=2, name="Šport")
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
    response = zahteva(client, "POST", "/api/auth/login", {
        "email": email,
        "password": GESLO
    })

    assert response.status_code == 200


def podatki_dogodka(**changes):
    rok = datetime.now(timezone.utc) + timedelta(days=1)
    zacetek = rok + timedelta(hours=2)

    data = {
        "question": "Ali bo fakulteta odprta?",
        "criterion": "Uradni podatki fakultete.",
        "category_id": 1,
        "deadline": rok.isoformat().replace("+00:00", "Z"),
        "starts_at": zacetek.isoformat().replace("+00:00", "Z")
    }

    data.update(changes)
    return data


@pytest.fixture
def dogodek(app):
    from app.services.scoring import meje_tedna

    zdaj = datetime.now(timezone.utc)
    _, konec = meje_tedna(zdaj)
    rok = zdaj + (konec - zdaj) / 2

    with app.app_context():
        event = Event(
            question="Ali bo fakulteta odprta?",
            criterion="Uradni podatki fakultete.",
            category_id=1,
            deadline=rok,
            starts_at=rok + timedelta(hours=1),
            created_by=1
        )

        db.session.add(event)
        db.session.commit()

        return event.id


def test_empty_events(client):
    response = client.get("/api/events")

    assert response.status_code == 200
    assert response.get_json() == []


def test_events(client, dogodek):
    response = client.get("/api/events")

    assert response.status_code == 200

    data = response.get_json()

    assert len(data) == 1
    assert data[0]["id"] == dogodek
    assert data[0]["category_name"] == "Fakulteta"
    assert data[0]["status"] == "open"
    assert data[0]["yes_percent"] is None
    assert data[0]["deadline"].endswith("Z")
    assert data[0]["starts_at"].endswith("Z")
    assert data[0]["created_at"].endswith("Z")


def test_category_filter(client, dogodek):
    response = client.get("/api/events?category=1")

    assert response.status_code == 200
    assert len(response.get_json()) == 1

    response = client.get("/api/events?category=2")

    assert response.status_code == 200
    assert response.get_json() == []


@pytest.mark.parametrize("category", ["abc", "0", "-1"])
def test_invalid_category(client, category):
    response = client.get("/api/events?category=" + category)

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_event_detail(client, dogodek):
    response = client.get(f"/api/events/{dogodek}")

    assert response.status_code == 200
    assert response.get_json()["id"] == dogodek


def test_missing_event(client):
    response = client.get("/api/events/99999")

    assert response.status_code == 404
    assert "error" in response.get_json()


def test_create_event(client):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "POST", "/api/events", podatki_dogodka()
    )

    assert response.status_code == 201
    assert response.get_json()["status"] == "open"
    assert response.get_json()["yes_percent"] is None


def test_invalid_event(client):
    prijava(client, "admin@example.com")

    response = zahteva(client, "POST", "/api/events", {})

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_update_event(client, dogodek):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "PATCH", f"/api/events/{dogodek}",
        {"question": "Novo vprašanje"}
    )

    assert response.status_code == 200
    assert response.get_json()["question"] == "Novo vprašanje"


def test_delete_event(client, dogodek):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "DELETE", f"/api/events/{dogodek}"
    )

    assert response.status_code == 200

    response = client.get(f"/api/events/{dogodek}")

    assert response.status_code == 404


@pytest.mark.parametrize("metoda,pot", [
    ("POST", "/api/events"),
    ("PATCH", "/api/events/1"),
    ("DELETE", "/api/events/1")
])
def test_student_permissions(client, metoda, pot):
    prijava(client, "student@example.com")

    response = zahteva(client, metoda, pot, {})

    assert response.status_code == 403
    assert "error" in response.get_json()


@pytest.mark.parametrize("metoda,pot", [
    ("POST", "/api/events"),
    ("PATCH", "/api/events/1"),
    ("DELETE", "/api/events/1")
])
def test_guest_permissions(client, metoda, pot):
    response = zahteva(client, metoda, pot, {})

    assert response.status_code == 401
    assert "error" in response.get_json()


def test_prediction(app, client, dogodek):
    prijava(client, "student@example.com")

    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "DA", "stake": 100}
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["user_id"] == 2
    assert data["event_id"] == dogodek
    assert data["answer"] == "DA"
    assert data["stake"] == 100
    assert data["balance"] == 900

    with app.app_context():
        napovedi = db.session.scalars(
            db.select(Prediction)
        ).all()

        assert len(napovedi) == 1
        assert napovedi[0].stake == 100

    response = client.get(f"/api/events/{dogodek}")

    assert response.get_json()["yes_percent"] == 100


def test_duplicate_prediction(client, dogodek):
    prijava(client, "student@example.com")

    pot = f"/api/events/{dogodek}/prediction"

    response = zahteva(
        client, "PUT", pot, {"answer": "DA", "stake": 100}
    )

    assert response.status_code == 200

    response = zahteva(
        client, "PUT", pot, {"answer": "NE", "stake": 200}
    )

    assert response.status_code == 409


@pytest.mark.parametrize("answer,stake", [
    ("DA", 75),
    ("DA", 550),
    ("DA", 0),
    ("DA", "100"),
    ("MOGOCE", 100)
])
def test_invalid_prediction(client, dogodek, answer, stake):
    prijava(client, "student@example.com")

    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": answer, "stake": stake}
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_prediction_without_login(client, dogodek):
    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "DA", "stake": 100}
    )

    assert response.status_code == 401


def test_admin_prediction(client, dogodek):
    prijava(client, "admin@example.com")

    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "DA", "stake": 100}
    )

    assert response.status_code == 403


def test_prediction_missing_event(client):
    prijava(client, "student@example.com")

    response = zahteva(
        client, "PUT", "/api/events/99999/prediction",
        {"answer": "DA", "stake": 100}
    )

    assert response.status_code == 404


def test_prediction_without_csrf(client, dogodek):
    prijava(client, "student@example.com")

    response = client.put(
        f"/api/events/{dogodek}/prediction",
        json={"answer": "DA", "stake": 100}
    )

    assert response.status_code == 400


def test_event_with_predictions(client, dogodek):
    prijava(client, "student@example.com")

    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "DA", "stake": 100}
    )

    assert response.status_code == 200

    prijava(client, "admin@example.com")

    response = zahteva(
        client, "DELETE", f"/api/events/{dogodek}"
    )

    assert response.status_code == 409

    response = zahteva(
        client, "PATCH", f"/api/events/{dogodek}",
        {"question": "Spremenjeno vprašanje"}
    )

    assert response.status_code == 409


def test_event_detail_guest(client, dogodek):
    response = client.get(f"/api/events/{dogodek}")

    assert response.status_code == 200

    data = response.get_json()

    assert data["my_prediction"] is None
    assert data["balance"] is None
    assert data["result"] is None
    assert data["result_source"] is None


def test_event_detail_student(client, dogodek):
    prijava(client, "student@example.com")

    response = client.get(f"/api/events/{dogodek}")

    assert response.status_code == 200
    assert response.get_json()["my_prediction"] is None
    assert response.get_json()["balance"] == 1000


def test_event_detail_with_prediction(client, dogodek):
    prijava(client, "student@example.com")

    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "DA", "stake": 100}
    )

    assert response.status_code == 200

    response = client.get(f"/api/events/{dogodek}")

    assert response.status_code == 200

    data = response.get_json()

    assert data["my_prediction"]["user_id"] == 2
    assert data["my_prediction"]["answer"] == "DA"
    assert data["my_prediction"]["stake"] == 100
    assert data["balance"] == 900


def test_event_detail_admin(client, dogodek):
    prijava(client, "admin@example.com")

    response = client.get(f"/api/events/{dogodek}")

    assert response.status_code == 200
    assert response.get_json()["my_prediction"] is None
    assert response.get_json()["balance"] is None


def test_prediction_privacy(app, client, dogodek):
    with app.app_context():
        db.session.add(
            User(
                id=3,
                email="student2@example.com",
                username="student2",
                password_hash=generate_password_hash(GESLO),
                role=VLOGA_STUDENT,
                faculty_id=1
            )
        )
        db.session.commit()

    prijava(client, "student@example.com")

    response = zahteva(
        client, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "DA", "stake": 100}
    )

    assert response.status_code == 200

    drugi = app.test_client()
    prijava(drugi, "student2@example.com")

    response = drugi.get(f"/api/events/{dogodek}")

    assert response.status_code == 200
    assert response.get_json()["my_prediction"] is None
    assert response.get_json()["balance"] == 1000

    response = zahteva(
        drugi, "PUT", f"/api/events/{dogodek}/prediction",
        {"answer": "NE", "stake": 200}
    )

    assert response.status_code == 200

    prvi_podatki = client.get(
        f"/api/events/{dogodek}"
    ).get_json()

    drugi_podatki = drugi.get(
        f"/api/events/{dogodek}"
    ).get_json()

    assert prvi_podatki["my_prediction"]["user_id"] == 2
    assert prvi_podatki["my_prediction"]["answer"] == "DA"
    assert prvi_podatki["balance"] == 900

    assert drugi_podatki["my_prediction"]["user_id"] == 3
    assert drugi_podatki["my_prediction"]["answer"] == "NE"
    assert drugi_podatki["balance"] == 800

    assert prvi_podatki["yes_percent"] == 50
    assert drugi_podatki["yes_percent"] == 50