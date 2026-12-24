"""Testi izračuna točk."""

from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.database import db
from app.models import Category, Event, Faculty, Prediction, User
from app.services.scoring import (
    dobicek_napovedi,
    meje_tedna,
    sprememba_stanja,
    stanje_tock,
    tedenski_dobicek,
    tedenske_tocke,
    sezonske_tocke,
    skupni_rezultat_sezone,
)

TESTNI_CAS = datetime(
    2026, 12, 21, 12, 0, tzinfo=timezone.utc
)


@pytest.fixture
def igra():
    app = create_app("sqlite://")

    with app.app_context():
        db.create_all()

        fakulteta = Faculty(
            name="Testna fakulteta",
            short_name="TF",
        )

        student = User(
            email="ana@student.um.si",
            username="ana",
            password_hash="x",
            faculty=fakulteta,
        )

        admin = User(
            email="admin@test.si",
            username="admin",
            password_hash="x",
            role="admin",
        )

        kategorija = Category(name="Vreme")

        db.session.add_all([
            student, admin, kategorija
        ])
        db.session.commit()

        yield student, admin, kategorija


def dodaj_napoved(
    igra,
    answer,
    stake,
    status,
    result,
    deadline=None,
):
    student, admin, kategorija = igra

    if deadline is None:
        deadline = TESTNI_CAS + timedelta(days=1)

    dogodek = Event(
        question="Testno vprašanje",
        criterion="Testni kriterij",
        category=kategorija,
        creator=admin,
        deadline=deadline,
        starts_at=deadline + timedelta(hours=1),
        status=status,
        result=result,
    )

    napoved = Prediction(
        user=student,
        event=dogodek,
        answer=answer,
        stake=stake,
    )

    db.session.add(napoved)
    db.session.commit()

    return dogodek


def test_meje_tedna():
    zacetek, konec = meje_tedna(TESTNI_CAS)

    assert zacetek == datetime(
        2026, 12, 20, 23, 0, tzinfo=timezone.utc
    )
    assert konec == datetime(
        2026, 12, 27, 23, 0, tzinfo=timezone.utc
    )


@pytest.mark.parametrize(
    "answer, stake, status, result, dobicek, stanje",
    [
        ("DA", 200, "closed", "DA", 200, 200),
        ("DA", 300, "closed", "NE", -300, -300),
        ("NE", 500, "closed", "NE", 500, 500),
        ("DA", 100, "open", None, 0, -100),
        ("DA", 100, "closed", None, 0, -100),
        ("NE", 400, "cancelled", None, 0, 0),
    ],
)
def test_izracun_napovedi(
    answer, stake, status, result, dobicek, stanje
):
    assert dobicek_napovedi(
        answer, stake, status, result
    ) == dobicek

    assert sprememba_stanja(
        answer, stake, status, result
    ) == stanje


def test_stanje_brez_napovedi(igra):
    student, _, _ = igra

    assert stanje_tock(student.id, TESTNI_CAS) == 1000
    assert tedenski_dobicek(student.id, TESTNI_CAS) == 0
    assert tedenske_tocke(student.id, TESTNI_CAS) == 1000


def test_tedensko_stanje_in_dobicek(igra):
    student, _, _ = igra

    dodaj_napoved(igra, "DA", 200, "closed", "DA")
    dodaj_napoved(igra, "NE", 300, "closed", "DA")
    dodaj_napoved(igra, "DA", 100, "open", None)
    dodaj_napoved(igra, "NE", 50, "cancelled", None)

    dodaj_napoved(
        igra, "DA", 500, "closed", "DA",
        TESTNI_CAS - timedelta(days=1),
    )

    assert stanje_tock(student.id, TESTNI_CAS) == 800
    assert tedenski_dobicek(student.id, TESTNI_CAS) == -100
    assert tedenske_tocke(student.id, TESTNI_CAS) == 900

def test_popravek_izida_in_nov_teden(igra):
    student, _, _ = igra

    dogodek = dodaj_napoved(
        igra, "DA", 500, "closed", "DA"
    )

    dodaj_napoved(igra, "DA", 500, "closed", "NE")
    dodaj_napoved(igra, "NE", 500, "closed", "DA")

    assert stanje_tock(student.id, TESTNI_CAS) == 500

    dogodek.result = "NE"
    db.session.commit()

    assert stanje_tock(student.id, TESTNI_CAS) == -500
    assert tedenski_dobicek(student.id, TESTNI_CAS) == -1500

    naslednji_teden = TESTNI_CAS + timedelta(days=7)

    assert stanje_tock(student.id, naslednji_teden) == 1000


def test_sezona_brez_napovedi(igra):
    student, _, _ = igra

    assert sezonske_tocke(
        student.id, TESTNI_CAS
    ) == 1000

    assert sezonske_tocke(
        student.id, TESTNI_CAS + timedelta(days=7)
    ) == 2000

    assert sezonske_tocke(
        student.id, TESTNI_CAS + timedelta(days=35)
    ) == 4000

    assert skupni_rezultat_sezone(
        student.id, TESTNI_CAS
    ) == 0


def test_rezultat_pred_zacetkom_sezone(igra):
    student, _, _ = igra

    pred_sezono = TESTNI_CAS - timedelta(days=1)

    assert sezonske_tocke(student.id, pred_sezono) == 0
    assert skupni_rezultat_sezone(
        student.id, pred_sezono
    ) == 0


def test_skupni_rezultat_sezone(igra):
    student, _, _ = igra

    dogodek = dodaj_napoved(
        igra, "DA", 200, "closed", "DA"
    )

    drugi_teden = TESTNI_CAS + timedelta(days=7)

    dodaj_napoved(
        igra, "NE", 300, "closed", "DA",
        drugi_teden,
    )

    dodaj_napoved(
        igra, "DA", 500, "closed", "DA",
        TESTNI_CAS - timedelta(days=1),
    )

    dodaj_napoved(
        igra, "DA", 500, "closed", "DA",
        TESTNI_CAS + timedelta(days=35),
    )

    assert skupni_rezultat_sezone(
        student.id, drugi_teden
    ) == -100

    assert sezonske_tocke(
        student.id, drugi_teden
    ) == 1900

    dogodek.result = "NE"
    db.session.commit()

    assert skupni_rezultat_sezone(
        student.id, drugi_teden
    ) == -500

    assert sezonske_tocke(
        student.id, drugi_teden
    ) == 1500

def test_ponovno_stanje_po_negativnem_stanju(igra):
    student, _, _ = igra

    prvi_dogodek = dodaj_napoved(
        igra, "DA", 500, "closed", "DA"
    )

    dodaj_napoved(
        igra, "DA", 500, "closed", "NE"
    )

    dodaj_napoved(
        igra, "DA", 450, "closed", "NE"
    )

    cakajoci_dogodek = dodaj_napoved(
        igra, "DA", 500, "open", None
    )

    assert stanje_tock(student.id, TESTNI_CAS) == 50

    prvi_dogodek.result = "NE"
    db.session.commit()

    assert stanje_tock(student.id, TESTNI_CAS) == -950

    cakajoci_dogodek.status = "closed"
    cakajoci_dogodek.result = "DA"
    db.session.commit()

    assert stanje_tock(student.id, TESTNI_CAS) == 50


def test_locevanje_tock_studentov(igra):
    student, admin, kategorija = igra

    drugi_student = User(
        email="marko@student.um.si",
        username="marko",
        password_hash="x",
        faculty=student.faculty,
    )

    db.session.add(drugi_student)
    db.session.commit()

    druga_igra = (
        drugi_student, admin, kategorija
    )

    dodaj_napoved(
        igra, "DA", 300, "closed", "DA"
    )

    dodaj_napoved(
        druga_igra, "NE", 200, "closed", "DA"
    )

    assert stanje_tock(student.id, TESTNI_CAS) == 1300

    assert stanje_tock(
        drugi_student.id, TESTNI_CAS
    ) == 800

    assert tedenski_dobicek(
        student.id, TESTNI_CAS
    ) == 300

    assert tedenski_dobicek(
        drugi_student.id, TESTNI_CAS
    ) == -200


def test_pozni_vnos_izida_prejsnjega_tedna(igra):
    student, _, _ = igra

    dogodek = dodaj_napoved(
        igra, "DA", 200, "open", None
    )

    naslednji_teden = TESTNI_CAS + timedelta(days=7)

    assert stanje_tock(student.id, TESTNI_CAS) == 800

    assert tedenski_dobicek(
        student.id, TESTNI_CAS
    ) == 0

    assert stanje_tock(
        student.id, naslednji_teden
    ) == 1000

    dogodek.status = "closed"
    dogodek.result = "DA"
    db.session.commit()

    assert stanje_tock(student.id, TESTNI_CAS) == 1200

    assert tedenski_dobicek(
        student.id, TESTNI_CAS
    ) == 200

    assert stanje_tock(
        student.id, naslednji_teden
    ) == 1000

    assert tedenski_dobicek(
        student.id, naslednji_teden
    ) == 0

    assert skupni_rezultat_sezone(
        student.id, naslednji_teden
    ) == 200

    assert sezonske_tocke(
        student.id, naslednji_teden
    ) == 2200


def test_napovedi_na_mejah_tedna(igra):
    student, _, _ = igra

    zacetek, konec = meje_tedna(TESTNI_CAS)

    dodaj_napoved(
        igra, "DA", 100, "closed", "DA",
        zacetek - timedelta(seconds=1),
    )

    dodaj_napoved(
        igra, "DA", 200, "closed", "DA",
        zacetek,
    )

    dodaj_napoved(
        igra, "DA", 300, "closed", "DA",
        konec - timedelta(seconds=1),
    )

    dodaj_napoved(
        igra, "DA", 400, "closed", "DA",
        konec,
    )

    assert stanje_tock(student.id, TESTNI_CAS) == 1500

    assert tedenski_dobicek(
        student.id, TESTNI_CAS
    ) == 500

    assert stanje_tock(student.id, konec) == 1400