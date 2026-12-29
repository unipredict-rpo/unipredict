"""Testi API-ja za registracijo, prijavo, odjavo, CSRF in fakultete."""

import pytest

from app import create_app
from app.database import db
from app.models import Faculty, VLOGA_STUDENT


GESLO = "TestnoGesloZaUniPredict123"


@pytest.fixture
def app():
    app = create_app("sqlite://")
    app.config.update(TESTING=True, SECRET_KEY="samo-za-testiranje")

    with app.app_context():
        db.create_all()
        db.session.add(
            Faculty(id=1, name="Testna fakulteta", short_name="TF")
        )
        db.session.commit()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def post(client, route, data=None):
    token = client.get("/api/auth/csrf").get_json()["csrf_token"]

    return client.post(
        "/api/auth/" + route,
        json=data if data is not None else {},
        headers={"X-CSRFToken": token}
    )


def student_data(**changes):
    data = {
        "email": "ana@student.um.si",
        "username": "ana",
        "password": GESLO,
        "faculty_id": 1
    }

    data.update(changes)
    return data


def test_csrf_token(client):
    response = client.get("/api/auth/csrf")

    assert response.status_code == 200
    assert response.get_json()["csrf_token"]


def test_registration(client):
    response = post(client, "register", student_data())

    assert response.status_code == 200

    data = response.get_json()

    assert data["id"] > 0
    assert data["username"] == "ana"
    assert data["email"] == "ana@student.um.si"
    assert data["role"] == VLOGA_STUDENT
    assert data["faculty_id"] == 1
    assert "password" not in data
    assert "password_hash" not in data


def test_duplicate_email(client):
    assert post(client, "register", student_data()).status_code == 200

    response = post(
        client, "register", student_data(username="maja")
    )

    assert response.status_code == 409
    assert "error" in response.get_json()


def test_duplicate_username(client):
    assert post(client, "register", student_data()).status_code == 200

    response = post(
        client, "register",
        student_data(email="maja@student.um.si")
    )

    assert response.status_code == 409
    assert "error" in response.get_json()


@pytest.mark.parametrize("changes", [
    {"password": "kratko"},
    {"username": "student@123"},
    {"email": "napacen"},
    {"faculty_id": 999}
])
def test_invalid_registration(client, changes):
    response = post(client, "register", student_data(**changes))

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_invalid_json(client):
    response = post(client, "register", ["napacni podatki"])

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_login(client):
    assert post(client, "register", student_data()).status_code == 200

    response = post(client, "login", {
        "email": "ana@student.um.si",
        "password": GESLO
    })

    assert response.status_code == 200
    assert response.get_json()["username"] == "ana"
    assert response.get_json()["role"] == VLOGA_STUDENT

    with client.session_transaction() as session:
        assert "_user_id" in session


def test_wrong_password(client):
    assert post(client, "register", student_data()).status_code == 200

    response = post(client, "login", {
        "email": "ana@student.um.si",
        "password": "napacno"
    })

    assert response.status_code == 401
    assert "error" in response.get_json()


def test_logout(client):
    assert post(client, "register", student_data()).status_code == 200

    assert post(client, "login", {
        "email": "ana@student.um.si",
        "password": GESLO
    }).status_code == 200

    response = post(client, "logout")

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_logout_without_login(client):
    response = post(client, "logout")

    assert response.status_code == 401
    assert "error" in response.get_json()


def test_missing_csrf(client):
    response = client.post(
        "/api/auth/register",
        json=student_data()
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_faculties_without_login(client):
    response = client.get("/api/faculties")

    assert response.status_code == 200


def test_faculties_data(client):
    response = client.get("/api/faculties")

    assert response.status_code == 200
    assert response.get_json() == [
        {
            "id": 1,
            "name": "Testna fakulteta",
            "short_name": "TF"
        }
    ]


def test_faculties_order(app, client):
    with app.app_context():
        db.session.add_all([
            Faculty(id=2, name="Fakulteta Z", short_name="ZF"),
            Faculty(id=3, name="Fakulteta A", short_name="AF")
        ])
        db.session.commit()

    response = client.get("/api/faculties")

    assert response.status_code == 200

    data = response.get_json()

    assert [item["short_name"] for item in data] == [
        "AF", "TF", "ZF"
    ]


def test_empty_faculties(app, client):
    with app.app_context():
        db.session.execute(db.delete(Faculty))
        db.session.commit()

    response = client.get("/api/faculties")

    assert response.status_code == 200
    assert response.get_json() == []