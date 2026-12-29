"""Testi baze: tabele, omejitve in začetni podatki."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.database import db
from app.models import DA, NE, VLOGA_ADMIN, Category, Event, Faculty, Prediction, User


@pytest.fixture
def app():
    """Aplikacija z začasno bazo SQLite v pomnilniku in ustvarjenimi tabelami."""
    app = create_app("sqlite://")
    with app.app_context():
        db.create_all()
        yield app


def ustvari_studenta(ime="ana"):
    fakulteta = Faculty(name=f"Fakulteta {ime}", short_name=ime.upper())
    student = User(
        email=f"{ime}@student.um.si",
        username=ime,
        password_hash="x",
        faculty=fakulteta,
    )
    db.session.add(student)
    db.session.commit()
    return student


def ustvari_dogodek(avtor):
    dogodek = Event(
        question="Ali bo jutri snežilo?",
        criterion="Podatki ARSO",
        category=Category(name="Vreme"),
        deadline=datetime.now(timezone.utc) + timedelta(days=1),
        starts_at=datetime.now(timezone.utc) + timedelta(days=2),
        creator=avtor,
    )
    db.session.add(dogodek)
    db.session.commit()
    return dogodek


def test_vse_tabele_obstajajo(app):
    tabele = set(inspect(db.engine).get_table_names())
    assert {"faculties", "categories", "users", "events", "predictions"} <= tabele


def test_privzete_vrednosti(app):
    student = ustvari_studenta()
    dogodek = ustvari_dogodek(student)
    assert student.role == "student"
    assert dogodek.status == "open"
    assert dogodek.result is None
    assert dogodek.created_at is not None

def test_enkraten_email(app):
    ana = ustvari_studenta("ana")
    db.session.add(
        User(email="ana@student.um.si", username="druga", password_hash="x", faculty=ana.faculty)
    )
    with pytest.raises(IntegrityError):
        db.session.commit()


def test_ena_napoved_na_dogodek(app):
    student = ustvari_studenta()
    dogodek = ustvari_dogodek(student)
    db.session.add(Prediction(user=student, event=dogodek, answer=DA, stake=100))
    db.session.commit()

    db.session.add(Prediction(user=student, event=dogodek, answer=NE, stake=50))
    with pytest.raises(IntegrityError):
        db.session.commit()


def test_seed(app, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "skrivnost123")
    runner = app.test_cli_runner()

    assert runner.invoke(args=["seed"]).exit_code == 0
    assert runner.invoke(args=["seed"]).exit_code == 0  # drugič nič ne podvoji

    admin = db.session.scalar(db.select(User).filter_by(username="admin"))
    assert admin.role == VLOGA_ADMIN
    assert admin.password_hash != "skrivnost123"
    assert db.session.scalar(db.select(db.func.count(User.id))) == 1
    assert db.session.scalar(db.select(Faculty).filter_by(short_name="FERI")) is not None


def test_seed_brez_gesla(app, monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    rezultat = app.test_cli_runner().invoke(args=["seed"])
    assert rezultat.exit_code != 0
    assert "ADMIN_PASSWORD" in rezultat.output



def test_rok_najkasneje_ob_zacetku(app):
    student = ustvari_studenta()
    dogodek = ustvari_dogodek(student)

    dogodek.deadline = dogodek.starts_at  # enak čas je dovoljen
    db.session.commit()

    dogodek.deadline = dogodek.starts_at + timedelta(hours=1)
    with pytest.raises(IntegrityError):
        db.session.commit()
