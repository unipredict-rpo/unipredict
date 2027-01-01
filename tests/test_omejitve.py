"""Testi omejitev v bazi: baza sama zavrne napačne podatke."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.database import db
from app.models import (
    DA,
    NE,
    STANJE_RAZVELJAVLJEN,
    STANJE_ZAKLJUCEN,
    VLOGA_ADMIN,
    Category,
    Event,
    Faculty,
    Prediction,
    User,
)

ROK = datetime(2026, 12, 30, 18, 0, tzinfo=timezone.utc)


@pytest.fixture
def app():
    """Aplikacija z začasno bazo SQLite v pomnilniku in ustvarjenimi tabelami."""
    app = create_app("sqlite://")
    with app.app_context():
        db.create_all()
        yield app


@pytest.fixture
def osnova(app):
    """Fakulteta, kategorija, študentka in odprt dogodek."""
    feri = Faculty(name="FERI", short_name="FERI")
    ana = User(email="ana@student.um.si", username="ana", password_hash="x", faculty=feri)
    dogodek = Event(
        question="Ali bo snežilo?",
        criterion="ARSO",
        category=Category(name="Vreme"),
        deadline=ROK,
        starts_at=ROK + timedelta(hours=1),
        creator=ana,
    )
    db.session.add_all([feri, ana, dogodek])
    db.session.commit()
    return {"feri": feri, "ana": ana, "dogodek": dogodek}


def zavrne(objekt):
    """Preveri, da baza objekt zavrne."""
    db.session.add(objekt)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


# Uporabniki

def test_neznana_vloga(osnova):
    zavrne(User(email="b@x.si", username="beta", password_hash="x", role="moderator", faculty=osnova["feri"]))


@pytest.mark.parametrize("vzdevek", ["ab", "a" * 21])
def test_dolzina_vzdevka(osnova, vzdevek):
    zavrne(User(email="b@x.si", username=vzdevek, password_hash="x", faculty=osnova["feri"]))


def test_student_brez_fakultete(osnova):
    zavrne(User(email="b@x.si", username="beta", password_hash="x"))


def test_admin_brez_fakultete_je_dovoljen(osnova):
    db.session.add(User(email="admin@x.si", username="admin", password_hash="x", role=VLOGA_ADMIN))
    db.session.commit()


# Dogodki

def test_neznano_stanje(osnova):
    osnova["dogodek"].status = "active"
    with pytest.raises(IntegrityError):
        db.session.commit()


def test_neznan_izid(osnova):
    osnova["dogodek"].result = "MOGOCE"
    with pytest.raises(IntegrityError):
        db.session.commit()


def test_zakljucen_brez_izida(osnova):
    osnova["dogodek"].status = STANJE_ZAKLJUCEN
    with pytest.raises(IntegrityError):
        db.session.commit()


def test_zakljucen_z_izidom_je_dovoljen(osnova):
    osnova["dogodek"].status = STANJE_ZAKLJUCEN
    osnova["dogodek"].result = DA
    db.session.commit()


def test_razveljavljen_z_izidom(osnova):
    osnova["dogodek"].status = STANJE_RAZVELJAVLJEN
    osnova["dogodek"].result = NE
    with pytest.raises(IntegrityError):
        db.session.commit()


# Napovedi

def test_neznan_odgovor(osnova):
    zavrne(Prediction(user=osnova["ana"], event=osnova["dogodek"], answer="MOGOCE", stake=100))


@pytest.mark.parametrize("zastavek", [0, 40, 75, 550])
def test_napacen_zastavek(osnova, zastavek):
    zavrne(Prediction(user=osnova["ana"], event=osnova["dogodek"], answer=DA, stake=zastavek))


@pytest.mark.parametrize("zastavek", [50, 250, 500])
def test_pravilen_zastavek(osnova, zastavek):
    db.session.add(Prediction(user=osnova["ana"], event=osnova["dogodek"], answer=DA, stake=zastavek))
    db.session.commit()
