"""Testi uporabnikov, sej in pravic na začasni bazi SQLite."""

import re
from datetime import datetime, timedelta, timezone

import pytest
from flask import jsonify, request
from flask_login import current_user, login_required
from flask_wtf.csrf import generate_csrf
from werkzeug.security import check_password_hash, generate_password_hash

from app import create_app
from app.database import db
from app.models import Faculty, User, Category, Event, VLOGA_ADMIN, VLOGA_STUDENT
from app.services.auth import (
    admin_required, register_user, sign_in, sign_out,
    student_required, user_payload,
)
from app.services.scoring import meje_tedna


GESLO = "TestnoGesloZaUniPredict123"


@pytest.fixture
def app():
    app = create_app("sqlite://")
    app.config.update(TESTING=True, SECRET_KEY="samo-za-testiranje")

    # Testne poti preverjajo servis, ne posegajo v API drugega člana.
    @app.get("/_test/csrf")
    def token():
        return jsonify(csrf_token=generate_csrf())

    @app.post("/_test/register")
    def register():
        data = request.get_json()
        user = register_user(data.get("email"), data.get("username"),
                             data.get("password"), data.get("faculty_id"))
        return jsonify(user_payload(user)), 201

    @app.post("/_test/login")
    def login():
        data = request.get_json()
        return jsonify(user_payload(sign_in(data.get("email"), data.get("password"))))

    @app.post("/_test/logout")
    @login_required
    def logout():
        sign_out()
        return "", 204

    @app.get("/_test/me")
    @login_required
    def me():
        return jsonify(user_payload(current_user))

    @app.get("/_test/admin")
    @admin_required
    def admin_page():
        return "admin", 200

    @app.get("/_test/student")
    @student_required
    def student_page():
        return "student", 200

    with app.app_context():
        db.create_all()

        db.session.add(
            Faculty(id=1, name="Testna fakulteta", short_name="TF")
        )

        admin = User(
            email="admin@unipredict.local",
            username="admin",
            password_hash=generate_password_hash(GESLO),
            role=VLOGA_ADMIN
        )

        kategorija = Category(id=1, name="Fakulteta")

        db.session.add_all([admin, kategorija])
        db.session.flush()

        zdaj = datetime.now(timezone.utc)
        _, konec_tedna = meje_tedna(zdaj)

        prihodnji_rok = zdaj + (konec_tedna - zdaj) / 2
        pretekli_rok = zdaj - timedelta(days=2)

        dogodki = [
            Event(
                id=2,
                question="Dogodek čaka na izid",
                criterion="Testni kriterij.",
                category_id=1,
                deadline=pretekli_rok,
                starts_at=pretekli_rok + timedelta(hours=1),
                status="open",
                created_by=admin.id
            ),
            Event(
                id=3,
                question="Dogodek z objavljenim izidom",
                criterion="Testni kriterij.",
                category_id=1,
                deadline=pretekli_rok,
                starts_at=pretekli_rok + timedelta(hours=1),
                status="closed",
                result="DA",
                result_source="Testni vir.",
                created_by=admin.id
            ),
            Event(
                id=4,
                question="Razveljavljen dogodek",
                criterion="Testni kriterij.",
                category_id=1,
                deadline=prihodnji_rok,
                starts_at=prihodnji_rok + timedelta(hours=1),
                status="cancelled",
                created_by=admin.id
            ),
            Event(
                id=5,
                question="Odprt testni dogodek",
                criterion="Testni kriterij.",
                category_id=1,
                deadline=prihodnji_rok,
                starts_at=prihodnji_rok + timedelta(hours=1),
                status="open",
                created_by=admin.id
            )
        ]

        db.session.add_all(dogodki)
        db.session.commit()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def post(client, route, data=None):
    token = client.get("/_test/csrf").get_json()["csrf_token"]
    return client.post("/_test/" + route, json=data or {}, headers={"X-CSRFToken": token})


def student_data(**changes):
    data = {
        "email": "ana@student.um.si",
        "username": "ana",
        "password": GESLO,
        "faculty_id": 1
    }
    data.update(changes)
    return data


def login_student(client):
    assert post(client, "register", student_data()).status_code == 201
    return post(client, "login", {
        "email": "ana@student.um.si",
        "password": GESLO
    })


def test_registration_and_password_hash(app, client):
    response = post(client, "register", student_data(role="admin"))
    assert response.status_code == 201
    data = response.get_json()
    assert data["role"] == VLOGA_STUDENT
    assert data["faculty_id"] == 1
    assert "password" not in data and "password_hash" not in data

    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(email=data["email"]))
        assert user.password_hash != GESLO
        assert check_password_hash(user.password_hash, GESLO)
        assert user.role == VLOGA_STUDENT


@pytest.mark.parametrize("changes", [
    {"email": "napacen"}, {"email": None}, {"username": "a"},
    {"username": "uporabnik z razmikom"}, {"password": "kratko"},
    {"password": None}, {"password": " " * 15}, {"password": "a" * 129},
    {"faculty_id": 999}, {"faculty_id": True}, {"faculty_id": "1"},
    {"faculty_id": None},
])
def test_invalid_registration(client, changes):
    assert post(client, "register", student_data(**changes)).status_code == 400


def test_duplicate_email_and_username(client):
    assert post(client, "register", student_data()).status_code == 201

    duplicate_email = post(
        client, "register",
        student_data(email="ANA@STUDENT.UM.SI", username="maja")
    )

    duplicate_username = post(
        client, "register",
        student_data(email="maja@student.um.si", username="ANA")
    )

    assert duplicate_email.status_code == 409
    assert duplicate_username.status_code == 409


def test_wrong_password_and_missing_account(client):
    assert post(client, "register", student_data()).status_code == 201

    wrong = post(client, "login", {
        "email": "ana@student.um.si",
        "password": "narobe"
    })

    missing = post(client, "login", {
        "email": "neznan@student.um.si",
        "password": "narobe"
    })

    assert wrong.status_code == missing.status_code == 401
    assert wrong.get_json() == missing.get_json()
    assert client.get("/_test/me").status_code == 401


def test_invalid_login_data(client):
    assert post(client, "login", {
        "email": 123,
        "password": GESLO
    }).status_code == 400

    assert post(client, "login", {
        "email": "ana@student.um.si",
        "password": []
    }).status_code == 400


def test_login_session_and_logout(client):
    assert login_student(client).status_code == 200
    assert client.get("/_test/me").get_json()["username"] == "ana"
    assert post(client, "logout").status_code == 204
    assert client.get("/_test/me").status_code == 401


def test_permissions_guest_student_admin(client):
    assert client.get("/_test/admin").status_code == 401
    assert client.get("/_test/student").status_code == 401

    assert login_student(client).status_code == 200
    assert client.get("/_test/student").status_code == 200
    assert client.get("/_test/admin").status_code == 403

    post(client, "logout")

    admin = post(client, "login", {
        "email": "admin@unipredict.local",
        "password": GESLO
    })

    assert admin.status_code == 200
    assert admin.get_json()["role"] == VLOGA_ADMIN
    assert client.get("/_test/student").status_code == 403
    assert client.get("/_test/admin").status_code == 200


def test_csrf_required_for_post(client):
    assert client.post(
        "/_test/register",
        json=student_data()
    ).status_code == 400

    assert client.post(
        "/_test/register",
        json=student_data(),
        headers={"X-CSRFToken": "napacen"}
    ).status_code == 400

    assert post(client, "register", student_data()).status_code == 201


def test_new_csrf_token_after_login(client):
    assert post(client, "register", student_data()).status_code == 201

    old_token = client.get("/_test/csrf").get_json()["csrf_token"]

    assert client.post(
        "/_test/login",
        json={"email": "ana@student.um.si", "password": GESLO},
        headers={"X-CSRFToken": old_token}
    ).status_code == 200

    assert client.post(
        "/_test/logout",
        headers={"X-CSRFToken": old_token}
    ).status_code == 400

    assert post(client, "logout").status_code == 204


def test_user_removed_between_requests(app, client):
    assert login_student(client).status_code == 200

    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(username="ana"))
        db.session.delete(user)
        db.session.commit()

    assert client.get("/_test/me").status_code == 401


@pytest.mark.parametrize("username", [
    "a" * 21, "ana.123", "ana-123", "ana 123"
])
def test_invalid_username(client, username):
    assert post(client, "register", student_data(
        username=username
    )).status_code == 400


def test_session_expiration(client, monkeypatch):
    assert login_student(client).status_code == 200

    with client.session_transaction() as session:
        expires_at = session["auth_expires_at"]

    monkeypatch.setattr(
        "app.services.auth.time", lambda: expires_at
    )

    assert client.get("/_test/me").status_code == 401


def test_student_na_lestvici(client):
    assert login_student(client).status_code == 200

    assert 'href="/lestvica"' in client.get("/").get_data(as_text=True)

    stran = client.get("/lestvica").get_data(as_text=True)

    assert "<strong>ana</strong>" in stran
    assert "<small>TF</small>" in stran
    assert "Tvoja uvrstitev" in stran


def test_neuvrscena_fakulteta(client):
    assert login_student(client).status_code == 200

    odgovor = client.get("/lestvica?group=faculties")
    assert odgovor.status_code == 200

    stran = odgovor.get_data(as_text=True)

    assert "Sezonska lestvica fakultet" in stran
    assert "Za to sezono še ni rezultatov." in stran
    assert 'class="rank-me"' not in stran
    assert "rank-summary" not in stran
    assert "rank-notice" not in stran


def test_admin_brez_osebne_uvrstitve(client):
    assert post(
        client, "register", student_data()
    ).status_code == 201

    assert post(client, "login", {
        "email": "admin@unipredict.local",
        "password": GESLO
    }).status_code == 200

    odgovor = client.get("/lestvica")
    assert odgovor.status_code == 200

    stran = odgovor.get_data(as_text=True)

    assert re.search(
        r'<div class="rank-identity">\s*ana\s*<span>TF</span>',
        stran
    )

    assert "1.000 TUM" in stran
    assert "Tvoja uvrstitev" not in stran
    assert "rank-notice" not in stran
    assert 'class="rank-me"' not in stran

    fakultete = client.get(
        "/lestvica?group=faculties"
    ).get_data(as_text=True)

    assert "Za to sezono še ni rezultatov." in fakultete
    assert "Tvoja fakulteta" not in fakultete
    assert "rank-notice" not in fakultete


def test_profil_uporablja_vzdevek_in_uvrstitev(client):
    assert login_student(client).status_code == 200

    stran = client.get("/?predogled=profil").get_data(as_text=True)

    assert '<h2 id="profile-name">ana</h2>' in stran
    assert '<b>TF</b>' in stran
    assert '<dd>1.</dd>' in stran
    assert 'name="fullName"' not in stran
    assert 'name="nickname"' in stran
    assert 'data-profile-nickname' not in stran


def test_administracija_ni_predogled_za_goste_ali_studente(client):
    client.application.debug = True

    pot = "/administracija?predogled=administracija"

    assert client.get(pot).status_code == 401

    assert login_student(client).status_code == 200

    assert client.get(pot).status_code == 403

    assert 'href="/administracija"' not in client.get(
        "/"
    ).get_data(as_text=True)

    odgovor = client.get("/dogodki/5")
    assert odgovor.status_code == 200

    stran = odgovor.get_data(as_text=True)

    assert 'id="event-prediction-form"' in stran
    assert 'data-preview="false"' in stran
    assert 'data-balance="1000"' in stran
    assert 'data-event-id="5"' in stran


def test_administracija_in_podrobnosti_brez_oddaje(client):
    assert post(client, "login", {
        "email": "admin@unipredict.local",
        "password": GESLO
    }).status_code == 200

    stran = client.get("/administracija").get_data(as_text=True)

    assert 'id="admin-events"' in stran and 'id="new-event"' in stran
    assert 'id="result-fields"' in stran and 'name="result_source"' in stran

    assert "Sodeluješ" not in client.get("/").get_data(as_text=True)

    for event_id, label in [
        (5, "Uredi dogodek"),
        (2, "Vnesi izid"),
        (3, "Popravi izid"),
        (4, "razveljavljen")
    ]:
        odgovor = client.get(f"/dogodki/{event_id}")
        assert odgovor.status_code == 200

        stran = odgovor.get_data(as_text=True)

        assert label in stran
        assert 'aria-label="Administracija"' in stran
        assert 'id="event-prediction-form"' not in stran
        assert "data-tum" not in stran
        assert ("action=cancel" in stran) == (event_id in (5, 2))


def test_moje_napovedi_samo_za_studenta(client):
    assert client.get("/moje-napovedi").status_code == 302

    assert login_student(client).status_code == 200

    odgovor = client.get("/moje-napovedi")
    assert odgovor.status_code == 200

    stran = odgovor.get_data(as_text=True)

    assert "Nisi še oddal nobene napovedi." in stran
    assert re.search(r"<dt>Uspešnost</dt>\s*<dd>—</dd>", stran)
    assert re.search(r"<dt>Aktivne napovedi</dt>\s*<dd>0</dd>", stran)
    assert re.search(r"<dt>Zaključene napovedi</dt>\s*<dd>0</dd>", stran)
    assert "1.000 TUM" in stran
    assert "my_predictions.js" not in stran

    profil = client.get("/?predogled=profil").get_data(as_text=True)

    assert 'href="/moje-napovedi"' in profil
    assert "1.000 TUM" in profil
    assert "Nisi še oddal nobene napovedi." in profil

    # Navigacijski meni prikazuje dejansko stanje točk.
    assert '<span data-tum>1.000 TUM</span>' in stran
    assert '<span data-tum>1.000 TUM</span>' in profil

    assert post(client, "logout").status_code == 204

    assert post(client, "login", {
        "email": "admin@unipredict.local",
        "password": GESLO
    }).status_code == 200

    assert client.get(
        "/moje-napovedi?predogled=napovedi"
    ).location == "/administracija"