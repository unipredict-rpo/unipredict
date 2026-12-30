"""Testi statistike in zgodovine napovedi študentov."""

from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.database import db
from app.models import Category, Event, Faculty, Prediction, User
from app.services.statistics import (
    statistika_studenta,
    zgodovina_napovedi,
)


TESTNI_CAS = datetime(
    2026, 12, 29, 12, 0,
    tzinfo=timezone.utc,
)


@pytest.fixture
def igra():
    app = create_app("sqlite://")
    app.config["SEASON_START"] = "2026-12-21"

    with app.app_context():
        db.create_all()

        admin = User(
            email="admin@test.si",
            username="admin",
            password_hash="x",
            role="admin",
        )

        fakulteta = Faculty(
            name="Fakulteta FERI",
            short_name="FERI",
        )

        kategorija = Category(name="Vreme")

        db.session.add_all([
            admin,
            fakulteta,
            kategorija,
        ])
        db.session.flush()

        def student(username):
            novi = User(
                email=f"{username}@student.um.si",
                username=username,
                password_hash="x",
                role="student",
                faculty=fakulteta,
            )

            db.session.add(novi)
            db.session.flush()

            return novi

        def napoved(
            uporabnik,
            answer="DA",
            stake=100,
            status="closed",
            result="DA",
            deadline=None,
        ):
            if deadline is None:
                deadline = TESTNI_CAS - timedelta(hours=2)

            dogodek = Event(
                question="Testno vprasanje",
                criterion="Testni kriterij",
                category=kategorija,
                creator=admin,
                deadline=deadline,
                starts_at=deadline + timedelta(hours=1),
                created_at=deadline - timedelta(days=2),
                status=status,
                result=result,
                result_source=(
                    "Testni vir"
                    if result is not None
                    else None
                ),
            )

            nova = Prediction(
                user=uporabnik,
                event=dogodek,
                answer=answer,
                stake=stake,
                created_at=deadline - timedelta(hours=1),
            )

            db.session.add(nova)
            db.session.flush()

            return nova

        try:
            yield student, napoved
        finally:
            db.session.remove()
            db.drop_all()


def test_student_brez_napovedi(igra):
    student, _ = igra

    ana = student("ana")

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    assert podatki["available_points"] == 1000
    assert podatki["total_predictions"] == 0
    assert podatki["success_percent"] is None
    assert podatki["history"] == []
    assert podatki["week"]["points"] == 1000
    assert podatki["season"]["points"] == 2000
    assert podatki["overall"]["profit"] == 0
    assert podatki["week"]["rank"] == 1
    assert zgodovina_napovedi(ana.id) == []


def test_pravilne_in_napacne_napovedi(igra):
    student, napoved = igra

    ana = student("ana")

    napoved(ana, "DA", 200, "closed", "DA")
    napoved(ana, "NE", 100, "closed", "DA")

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    statistika = podatki["overall"]

    assert statistika["total_predictions"] == 2
    assert statistika["correct_predictions"] == 1
    assert statistika["incorrect_predictions"] == 1
    assert statistika["resolved_predictions"] == 2
    assert statistika["success_percent"] == 50.0
    assert statistika["profit"] == 100

    assert podatki["available_points"] == 1100
    assert podatki["week"]["points"] == 1100
    assert podatki["season"]["points"] == 2100


def test_cakajoce_napovedi(igra):
    student, napoved = igra

    ana = student("ana")

    napoved(
        ana,
        "DA",
        300,
        "open",
        None,
        deadline=TESTNI_CAS + timedelta(hours=2),
    )

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    assert podatki["available_points"] == 700
    assert podatki["week"]["points"] == 1000
    assert podatki["overall"]["pending_predictions"] == 1
    assert podatki["overall"]["resolved_predictions"] == 0
    assert podatki["success_percent"] is None
    assert podatki["overall"]["profit"] == 0

    zapis = podatki["history"][0]

    assert zapis["status"] == "pending"
    assert zapis["profit"] == 0
    assert zapis["balance_change"] == -300


def test_razveljavljene_napovedi(igra):
    student, napoved = igra

    ana = student("ana")

    napoved(ana, "NE", 400, "cancelled", None)

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    assert podatki["available_points"] == 1000
    assert podatki["week"]["points"] == 1000
    assert podatki["overall"]["cancelled_predictions"] == 1
    assert podatki["overall"]["resolved_predictions"] == 0
    assert podatki["success_percent"] is None

    zapis = podatki["history"][0]

    assert zapis["status"] == "cancelled"
    assert zapis["profit"] == 0
    assert zapis["balance_change"] == 0


def test_odstotek_uspesnosti(igra):
    student, napoved = igra

    ana = student("ana")

    napoved(ana, "DA", 100, "closed", "DA")
    napoved(ana, "NE", 100, "closed", "NE")
    napoved(ana, "DA", 100, "closed", "NE")
    napoved(ana, "DA", 100, "open", None)
    napoved(ana, "NE", 100, "cancelled", None)

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    statistika = podatki["overall"]

    assert statistika["total_predictions"] == 5
    assert statistika["correct_predictions"] == 2
    assert statistika["incorrect_predictions"] == 1
    assert statistika["pending_predictions"] == 1
    assert statistika["cancelled_predictions"] == 1
    assert statistika["resolved_predictions"] == 3
    assert statistika["success_percent"] == 66.67


def test_locevanje_uporabnikov(igra):
    student, napoved = igra

    ana = student("ana")
    bor = student("bor")

    anina = napoved(
        ana, "DA", 200, "closed", "DA"
    )

    napoved(
        bor, "DA", 500, "closed", "NE"
    )

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    assert podatki["total_predictions"] == 1
    assert podatki["available_points"] == 1200
    assert podatki["overall"]["profit"] == 200
    assert podatki["success_percent"] == 100.0

    assert [
        zapis["id"]
        for zapis in podatki["history"]
    ] == [anina.id]


def test_casovne_meje_tedna(igra):
    student, napoved = igra

    ana = student("ana")

    # Ponedeljek 28. 12. ob 00:00 po slovenskem času.
    zacetek = datetime(
        2026, 12, 27, 23, 0,
        tzinfo=timezone.utc,
    )

    konec = zacetek + timedelta(days=7)

    napoved(
        ana, "DA", 100, "closed", "DA",
        deadline=zacetek - timedelta(seconds=1),
    )

    napoved(
        ana, "DA", 200, "closed", "DA",
        deadline=zacetek,
    )

    napoved(
        ana, "NE", 100, "open", None,
        deadline=konec,
    )

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    assert podatki["week"]["total_predictions"] == 1
    assert podatki["week"]["profit"] == 200
    assert podatki["week"]["points"] == 1200

    assert podatki["season"]["total_predictions"] == 2
    assert podatki["season"]["profit"] == 300


def test_tedenska_in_sezonska_statistika(igra):
    student, napoved = igra

    ana = student("ana")

    prejsnji_teden = datetime(
        2026, 12, 23, 12, 0,
        tzinfo=timezone.utc,
    )

    napoved(
        ana, "DA", 300, "closed", "DA",
        deadline=prejsnji_teden,
    )

    napoved(ana, "NE", 100, "closed", "DA")

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    assert podatki["week"]["profit"] == -100
    assert podatki["week"]["points"] == 900
    assert podatki["available_points"] == 900

    assert podatki["season"]["profit"] == 200
    assert podatki["season"]["points"] == 2200
    assert podatki["season"]["total_predictions"] == 2


def test_razvrscanje_zgodovine(igra):
    student, napoved = igra

    ana = student("ana")

    prva = napoved(
        ana,
        "DA",
        100,
        "closed",
        "DA",
        deadline=TESTNI_CAS - timedelta(days=3),
    )

    druga = napoved(
        ana,
        "NE",
        200,
        "closed",
        "DA",
        deadline=TESTNI_CAS - timedelta(days=2),
    )

    tretja = napoved(
        ana,
        "DA",
        300,
        "open",
        None,
        deadline=TESTNI_CAS + timedelta(hours=2),
    )

    zgodovina = zgodovina_napovedi(ana.id)

    assert [
        zapis["id"] for zapis in zgodovina
    ] == [
        tretja.id,
        druga.id,
        prva.id,
    ]

    assert [
        zapis["status"] for zapis in zgodovina
    ] == [
        "pending",
        "incorrect",
        "correct",
    ]

    assert [
        zapis["profit"] for zapis in zgodovina
    ] == [0, -200, 100]

    assert zgodovina[0]["created_at"].endswith("Z")
    assert zgodovina[0]["deadline"].endswith("Z")
    assert zgodovina[0]["question"] == "Testno vprasanje"


def test_popravek_izida(igra):
    student, napoved = igra

    ana = student("ana")

    zapis = napoved(
        ana, "DA", 500, "closed", "DA"
    )

    pred = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    assert pred["available_points"] == 1500
    assert pred["success_percent"] == 100.0
    assert pred["overall"]["profit"] == 500

    zapis.event.result = "NE"
    db.session.flush()

    po = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    assert po["available_points"] == 500
    assert po["success_percent"] == 0.0
    assert po["overall"]["profit"] == -500
    assert po["history"][0]["status"] == "incorrect"
    assert po["history"][0]["balance_change"] == -500


def test_mesto_na_lestvici(igra):
    student, napoved = igra

    ana = student("ana")
    bor = student("bor")
    cilka = student("cilka")

    napoved(
        ana, "DA", 500, "closed", "DA",
        deadline=datetime(
            2026, 12, 23, 12, 0,
            tzinfo=timezone.utc,
        ),
    )

    napoved(bor, "DA", 200, "closed", "DA")
    napoved(cilka, "NE", 100, "closed", "DA")

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    assert podatki["week"]["rank"] == 2
    assert podatki["season"]["rank"] == 1


def test_zgodovina_tednov(igra):
    student, napoved = igra

    ana = student("ana")

    napoved(
        ana, "DA", 200, "closed", "DA",
        deadline=datetime(
            2026, 12, 23, 12, 0,
            tzinfo=timezone.utc,
        ),
    )

    napoved(ana, "NE", 100, "closed", "DA")
    napoved(
        ana, "DA", 200, "open", None,
        deadline=TESTNI_CAS + timedelta(hours=2),
    )

    podatki = statistika_studenta(
        ana.id, TESTNI_CAS
    )

    tedni = podatki["weekly_history"]

    assert len(tedni) == 2

    assert tedni[0]["week"] == 1
    assert tedni[0]["points"] == 1200
    assert tedni[0]["available_points"] == 1200
    assert tedni[0]["profit"] == 200

    assert tedni[1]["week"] == 2
    assert tedni[1]["points"] == 900
    assert tedni[1]["available_points"] == 700
    assert tedni[1]["profit"] == -100

    assert tedni[0]["end"] == tedni[1]["start"]