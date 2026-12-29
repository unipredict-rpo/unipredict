"""Testi lestvic študentov in fakultet."""

from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.database import db
from app.models import Category, Event, Faculty, Prediction, User
from app.services.leaderboards import (
    lestvica_fakultet,
    lestvica_studentov,
)


TESTNI_CAS = datetime(
    2026, 12, 29, 12, 0,
    tzinfo=timezone.utc,
)


@pytest.fixture
def igra():
    app = create_app("sqlite://")

    with app.app_context():
        db.create_all()

        admin = User(
            email="admin@test.si",
            username="admin",
            password_hash="x",
            role="admin",
        )

        kategorija = Category(name="Vreme")

        db.session.add_all([admin, kategorija])
        db.session.flush()

        def fakulteta(kratica):
            nova = Faculty(
                name=f"Fakulteta {kratica}",
                short_name=kratica,
            )

            db.session.add(nova)
            db.session.flush()

            return nova

        def student(username, fac):
            novi = User(
                email=f"{username}@student.um.si",
                username=username,
                password_hash="x",
                role="student",
                faculty=fac,
            )

            db.session.add(novi)
            db.session.flush()

            return novi

        def napoved(
            uporabnik,
            answer,
            stake,
            status,
            result,
            deadline=None,
        ):
            if deadline is None:
                deadline = TESTNI_CAS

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

            nova_napoved = Prediction(
                user=uporabnik,
                event=dogodek,
                answer=answer,
                stake=stake,
                created_at=deadline - timedelta(hours=1),
            )

            db.session.add(nova_napoved)
            db.session.flush()

            return dogodek

        yield fakulteta, student, napoved

        db.session.remove()
        db.drop_all()


def test_prazni_lestvici(igra):
    assert lestvica_studentov(
        "week", TESTNI_CAS
    ) == []

    assert lestvica_studentov(
        "season", TESTNI_CAS
    ) == []

    assert lestvica_fakultet(TESTNI_CAS) == []


def test_lestvica_studentov_in_izenačena_mesta(igra):
    fakulteta, student, napoved = igra

    feri = fakulteta("FERI")

    ana = student("ana", feri)
    bor = student("bor", feri)
    cilka = student("cilka", feri)
    dan = student("dan", feri)
    student("eva", feri)

    napoved(ana, "DA", 500, "closed", "DA")
    napoved(bor, "DA", 300, "closed", "DA")
    napoved(cilka, "NE", 300, "closed", "NE")
    napoved(dan, "DA", 200, "closed", "NE")

    napoved(bor, "DA", 200, "open", None)
    napoved(cilka, "DA", 100, "cancelled", None)

    lestvica = lestvica_studentov(
        "week", TESTNI_CAS
    )

    assert [s["username"] for s in lestvica] == [
        "ana", "bor", "cilka", "eva", "dan"
    ]

    assert [s["rank"] for s in lestvica] == [
        1, 2, 2, 4, 5
    ]

    assert [s["points"] for s in lestvica] == [
        1500, 1300, 1300, 1000, 800
    ]

    assert [s["profit"] for s in lestvica] == [
        500, 300, 300, 0, -200
    ]

    assert all(
        s["faculty_id"] == feri.id
        for s in lestvica
    )


def test_sezonska_lestvica_in_popravek_izida(igra):
    fakulteta, student, napoved = igra

    feri = fakulteta("FERI")

    ana = student("ana", feri)
    bor = student("bor", feri)

    prejsnji_teden = TESTNI_CAS - timedelta(days=7)
    prihodnji_teden = TESTNI_CAS + timedelta(days=7)

    dogodek = napoved(
        ana, "DA", 500, "open", None,
        prejsnji_teden,
    )

    napoved(bor, "DA", 100, "closed", "NE")

    napoved(
        ana, "DA", 300, "open", None,
        prihodnji_teden,
    )

    lestvica = lestvica_studentov(
        "season", TESTNI_CAS
    )

    assert lestvica[0]["username"] == "ana"
    assert lestvica[0]["points"] == 2000

    dogodek.status = "closed"
    dogodek.result = "DA"
    dogodek.result_source = "Testni vir"
    db.session.flush()

    lestvica = lestvica_studentov(
        "season", TESTNI_CAS
    )

    assert lestvica[0]["username"] == "ana"
    assert lestvica[0]["points"] == 2500
    assert lestvica[0]["profit"] == 500

    dogodek.result = "NE"
    db.session.flush()

    lestvica = lestvica_studentov(
        "season", TESTNI_CAS
    )

    assert lestvica[0]["username"] == "bor"
    assert lestvica[0]["points"] == 1900

    assert lestvica[1]["username"] == "ana"
    assert lestvica[1]["points"] == 1500
    assert lestvica[1]["profit"] == -500


def test_lestvica_fakultet(igra):
    fakulteta, student, napoved = igra

    feri = fakulteta("FERI")
    epf = fakulteta("EPF")
    fov = fakulteta("FOV")
    pf = fakulteta("PF")

    # FERI: (500 + 100 - 300) / 3 = 100
    a = student("ana", feri)
    b = student("bor", feri)
    c = student("cilka", feri)

    student("neaktivni", feri)

    napoved(a, "DA", 500, "closed", "DA")
    napoved(b, "DA", 100, "closed", "DA")
    napoved(c, "DA", 300, "closed", "NE")

    # EPF: (200 + 100 + 0) / 3 = 100
    d = student("david", epf)
    e = student("eva", epf)
    f = student("filip", epf)

    napoved(d, "DA", 200, "closed", "DA")
    napoved(e, "DA", 100, "closed", "DA")
    napoved(f, "DA", 100, "open", None)

    # FOV: premalo sodelujocih studentov.
    g = student("gregor", fov)
    h = student("hana", fov)
    i = student("iva", fov)

    napoved(g, "DA", 500, "closed", "DA")
    napoved(h, "DA", 500, "closed", "DA")

    napoved(
        i, "DA", 500, "closed", "DA",
        TESTNI_CAS - timedelta(days=14),
    )

    # PF: (-50 - 50 - 50) / 3 = -50
    for username in ("jaka", "katja", "luka"):
        uporabnik = student(username, pf)
        napoved(
            uporabnik, "DA", 50, "closed", "NE"
        )

    lestvica = lestvica_fakultet(TESTNI_CAS)

    assert [
        f["faculty_short_name"]
        for f in lestvica
    ] == ["EPF", "FERI", "PF"]

    assert [f["rank"] for f in lestvica] == [
        1, 1, 3
    ]

    assert [
        f["active_students"]
        for f in lestvica
    ] == [3, 3, 3]

    assert [
        f["average_profit"]
        for f in lestvica
    ] == [100.0, 100.0, -50.0]


def test_decimalno_povprecje_fakultet(igra):
    fakulteta, student, napoved = igra

    feri = fakulteta("FERI")
    epf = fakulteta("EPF")

    for indeks in range(3):
        uporabnik = student(
            f"feri{indeks}", feri
        )

        if indeks == 0:
            napoved(
                uporabnik, "DA", 50, "closed", "DA"
            )
        else:
            napoved(
                uporabnik, "DA", 50, "cancelled", None
            )

    for indeks in range(4):
        uporabnik = student(
            f"epf{indeks}", epf
        )

        if indeks == 0:
            napoved(
                uporabnik, "DA", 50, "closed", "DA"
            )
        else:
            napoved(
                uporabnik, "DA", 50, "cancelled", None
            )

    lestvica = lestvica_fakultet(TESTNI_CAS)

    assert lestvica[0]["faculty_short_name"] == "FERI"
    assert lestvica[0]["average_profit"] == pytest.approx(
        50 / 3
    )

    assert lestvica[1]["faculty_short_name"] == "EPF"
    assert lestvica[1]["average_profit"] == 12.5


def test_casovne_meje_tedna(igra):
    fakulteta, student, napoved = igra

    feri = fakulteta("FERI")
    ana = student("ana", feri)

    zacetek = datetime(
        2026, 12, 27, 23, 0,
        tzinfo=timezone.utc,
    )

    konec = zacetek + timedelta(days=7)

    napoved(
        ana, "DA", 300, "closed", "DA",
        zacetek - timedelta(seconds=1),
    )

    napoved(
        ana, "DA", 100, "closed", "DA",
        zacetek,
    )

    napoved(
        ana, "DA", 50, "closed", "NE",
        konec - timedelta(seconds=1),
    )

    napoved(
        ana, "DA", 500, "open", None,
        konec,
    )

    lestvica = lestvica_studentov(
        "week", TESTNI_CAS
    )

    assert lestvica[0]["points"] == 1050
    assert lestvica[0]["profit"] == 50


def test_neveljavno_obdobje():
    with pytest.raises(ValueError):
        lestvica_studentov(
            "month", TESTNI_CAS
        )