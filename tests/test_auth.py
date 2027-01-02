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


def element(stran, element_id):
    oznaka = re.search(
        rf'<[a-zA-Z][\w-]*\b[^>]*\bid="{re.escape(element_id)}"[^>]*>', stran
    )
    assert oznaka is not None, f"Manjka element {element_id}"
    return oznaka.group(0)


def je_skrit(stran, element_id):
    return re.search(r'\s+hidden(?:\s|=|>)', element(stran, element_id)) is not None


def api_podatki(client, pot):
    odgovor = client.get(pot)
    assert odgovor.status_code == 200
    return odgovor.get_json()


def test_student_na_lestvici(client):
    assert login_student(client).status_code == 200
    assert 'href="/lestvica"' in client.get("/").get_data(as_text=True)
    odgovor = client.get("/lestvica")
    assert odgovor.status_code == 200
    stran = odgovor.get_data(as_text=True)
    assert 'data-admin="false"' in element(stran, "leaderboard")
    assert 'data-group="students"' in element(stran, "leaderboard")
    assert 'data-period="week"' in element(stran, "leaderboard")
    assert "Nalaganje lestvice..." in stran
    assert "leaderboard.js" in stran
    profil = api_podatki(client, "/api/profile")
    rows = api_podatki(client, "/api/leaderboards/students?period=week")
    row = next(r for r in rows if r["user_id"] == profil["id"])
    assert row["username"] == "ana"
    assert row["faculty_short_name"] == "TF"
    assert row["rank"] == 1
    assert row["points"] == 1000


def test_neuvrscena_fakulteta(client):
    assert login_student(client).status_code == 200
    odgovor = client.get("/lestvica?group=faculties")
    assert odgovor.status_code == 200
    stran = odgovor.get_data(as_text=True)
    assert "Sezonska lestvica fakultet" in stran
    assert 'data-group="faculties"' in element(stran, "leaderboard")
    assert "Nalaganje lestvice..." in stran
    assert 'class="rank-me"' not in stran
    assert "rank-summary" not in stran
    assert "rank-notice" not in stran
    assert api_podatki(client, "/api/leaderboards/faculties") == []


def test_admin_brez_osebne_uvrstitve(client):
    assert post(client, "register", student_data()).status_code == 201
    assert post(client, "login", {
        "email": "admin@unipredict.local", "password": GESLO
    }).status_code == 200
    odgovor = client.get("/lestvica")
    assert odgovor.status_code == 200
    stran = odgovor.get_data(as_text=True)
    assert 'data-admin="true"' in element(stran, "leaderboard")
    assert "Tvoja uvrstitev" not in stran
    assert "rank-notice" not in stran
    assert 'class="rank-me"' not in stran
    profil = api_podatki(client, "/api/profile")
    rows = api_podatki(client, "/api/leaderboards/students?period=week")
    assert profil["role"] == VLOGA_ADMIN
    assert len(rows) == 1
    assert rows[0]["username"] == "ana"
    assert rows[0]["faculty_short_name"] == "TF"
    assert rows[0]["points"] == 1000
    assert all(r["user_id"] != profil["id"] for r in rows)
    assert client.get("/api/profile/statistics").status_code == 403
    fakultete = client.get("/lestvica?group=faculties").get_data(as_text=True)
    assert 'data-admin="true"' in element(fakultete, "leaderboard")
    assert "Tvoja fakulteta" not in fakultete
    assert "rank-notice" not in fakultete
    assert api_podatki(client, "/api/leaderboards/faculties") == []


def test_profil_uporablja_vzdevek_in_uvrstitev(client):
    assert login_student(client).status_code == 200
    odgovor = client.get("/?predogled=profil")
    assert odgovor.status_code == 200
    stran = odgovor.get_data(as_text=True)
    assert '<h2 id="profile-name">Nalaganje...</h2>' in stran
    assert '<b id="profile-faculty"></b>' in stran
    assert '<dd id="profile-rank">—</dd>' in stran
    assert 'name="fullName"' not in stran
    assert 'name="nickname"' in stran
    assert 'data-profile-nickname' not in stran
    assert "profile.js" in stran
    profil = api_podatki(client, "/api/profile")
    assert profil["username"] == "ana"
    fakultete = api_podatki(client, "/api/faculties")
    assert next(f for f in fakultete if f["id"] == profil["faculty_id"])["short_name"] == "TF"
    stats = api_podatki(client, "/api/profile/statistics")
    assert stats["week"]["rank"] == 1


def test_administracija_ni_predogled_za_goste_ali_studente(client):
    client.application.debug = True
    pot = "/administracija?predogled=administracija"
    assert client.get(pot).status_code == 401
    assert login_student(client).status_code == 200
    assert client.get(pot).status_code == 403
    assert 'href="/administracija"' not in client.get("/").get_data(as_text=True)
    odgovor = client.get("/dogodki/5")
    assert odgovor.status_code == 200
    stran = odgovor.get_data(as_text=True)
    obrazec = element(stran, "event-prediction-form")
    assert 'data-preview="false"' in obrazec
    assert 'data-balance=""' in obrazec
    assert 'data-event-id="5"' in obrazec
    assert je_skrit(stran, "event-prediction-form")
    dogodek = api_podatki(client, "/api/events/5")
    assert dogodek["balance"] == 1000
    assert dogodek["state"] == "open"
    assert dogodek["my_prediction"] is None


def test_administracija_in_podrobnosti_brez_oddaje(client):
    assert post(client, "login", {
        "email": "admin@unipredict.local", "password": GESLO
    }).status_code == 200
    stran = client.get("/administracija").get_data(as_text=True)
    assert 'id="admin-events"' in stran and 'id="new-event"' in stran
    assert 'id="result-fields"' in stran and 'name="result_source"' in stran
    assert all(
    dogodek["my_prediction"] is None
    for dogodek in client.get("/api/events").get_json()
)
    for event_id, state in [(5, "open"), (2, "waiting"), (3, "resolved"), (4, "cancelled")]:
        odgovor = client.get(f"/dogodki/{event_id}")
        assert odgovor.status_code == 200
        stran = odgovor.get_data(as_text=True)
        assert 'aria-label="Administracija"' in stran
        assert 'id="event-prediction-form"' not in stran
        assert "data-tum" not in stran
        assert je_skrit(stran, "event-admin-action")
        assert je_skrit(stran, "event-admin-cancel")
        dogodek = api_podatki(client, f"/api/events/{event_id}")
        assert dogodek["state"] == state
        assert dogodek["balance"] is None
        assert dogodek["my_prediction"] is None
        if state == "resolved":
            assert dogodek["result"] == "DA"
            assert dogodek["result_source"] == "Testni vir."
    token = api_podatki(client, "/api/auth/csrf")["csrf_token"]
    assert client.put("/api/events/5/prediction", json={"answer": "DA", "stake": 50},
                      headers={"X-CSRFToken": token}).status_code == 403


def test_moje_napovedi_samo_za_studenta(client):
    assert client.get("/moje-napovedi").status_code == 302
    assert client.get("/api/profile/statistics").status_code == 401
    assert login_student(client).status_code == 200
    odgovor = client.get("/moje-napovedi")
    assert odgovor.status_code == 200
    stran = odgovor.get_data(as_text=True)
    assert "Nisi še oddal nobene napovedi." in stran
    assert je_skrit(stran, "my-history")
    assert je_skrit(stran, "my-no-history")
    for id in ("my-success", "my-active", "my-finished"):
        assert re.search(rf'<dd id="{id}">\s*—\s*</dd>', stran)
    assert "my_predictions.js" in stran
    profil = client.get("/?predogled=profil").get_data(as_text=True)
    assert 'href="/moje-napovedi"' in profil
    assert je_skrit(profil, "profile-history-panel")
    assert je_skrit(profil, "profile-empty")
    assert '<span data-tum>— TUM</span>' in stran
    assert '<span data-tum>— TUM</span>' in profil
    stats = api_podatki(client, "/api/profile/statistics")
    assert stats["history"] == []
    assert stats["available_points"] == 1000
    assert stats["total_predictions"] == 0
    assert stats["success_percent"] is None
    assert stats["overall"]["pending_predictions"] == 0
    assert stats["overall"]["resolved_predictions"] == 0
    assert stats["overall"]["cancelled_predictions"] == 0
    assert post(client, "logout").status_code == 204
    assert post(client, "login", {
        "email": "admin@unipredict.local", "password": GESLO
    }).status_code == 200
    assert client.get("/moje-napovedi?predogled=napovedi").location == "/administracija"
    assert client.get("/api/profile/statistics").status_code == 403
