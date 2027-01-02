"""Osnovni testi: stran, API in povezava z bazo."""

import re
from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.database import db
from app.models import Category, Event, User
from app.services.scoring import meje_tedna


@pytest.fixture
def client():
    """Odjemalec z začasno bazo SQLite v pomnilniku."""
    app = create_app("sqlite://")

    with app.app_context():
        db.create_all()

        kategorija = Category(id=1, name="Fakulteta")

        admin = User(
            id=1,
            email="admin@example.com",
            username="admin",
            password_hash="test",
            role="admin"
        )

        db.session.add_all([kategorija, admin])
        db.session.flush()

        zdaj = datetime.now(timezone.utc)
        _, konec_tedna = meje_tedna(zdaj)

        rok = zdaj + (konec_tedna - zdaj) / 2

        dogodki = [
            Event(
                id=1,
                question="Ali bo FERI zmagal na košarkarskem turnirju?",
                criterion="Uradni rezultat turnirja.",
                category_id=1,
                deadline=rok,
                starts_at=rok + timedelta(hours=1),
                status="open",
                created_by=1
            ),
            Event(
                id=4,
                question="Razveljavljen testni dogodek",
                criterion="Testni kriterij.",
                category_id=1,
                deadline=rok,
                starts_at=rok + timedelta(hours=1),
                status="cancelled",
                created_by=1
            ),
            Event(
                id=5,
                question="Odprt testni dogodek",
                criterion="Testni kriterij.",
                category_id=1,
                deadline=rok,
                starts_at=rok + timedelta(hours=1),
                status="open",
                created_by=1
            ),
            Event(
                id=11,
                question="Dogodek prihodnji teden",
                criterion="Testni kriterij.",
                category_id=1,
                deadline=konec_tedna + timedelta(days=1),
                starts_at=konec_tedna + timedelta(days=1, hours=1),
                status="open",
                created_by=1
            )
        ]

        db.session.add_all(dogodki)
        db.session.commit()

    yield app.test_client()

    with app.app_context():
        db.session.remove()
        db.drop_all()


def element(stran, element_id):
    """Vrne začetno oznako HTML-elementa z izbranim ID-jem."""
    rezultat = re.search(
        rf'<[a-zA-Z][\w-]*\b[^>]*\bid="{re.escape(element_id)}"[^>]*>',
        stran
    )

    assert rezultat is not None, f"Manjka element {element_id}"

    return rezultat.group(0)


def je_skrit(stran, element_id):
    """Preveri, ali ima element atribut hidden."""
    return re.search(
        r'\s+hidden(?:\s|=|>)',
        element(stran, element_id)
    ) is not None


def test_zacetna_stran(client):
    odgovor = client.get("/")
    assert odgovor.status_code == 200
    assert "UniPredict" in odgovor.get_data(as_text=True)


def test_health(client):
    odgovor = client.get("/api/health")
    assert odgovor.status_code == 200
    assert odgovor.get_json() == {"status": "ok", "database": "ok"}


def test_health_brez_baze():
    client = create_app("sqlite:////ni/take/mape/baza.db").test_client()
    assert client.get("/api/health").status_code == 503


def test_podrobnosti_dogodka_so_javne(client):
    odgovor = client.get("/dogodki/1")
    assert odgovor.status_code == 200

    stran = odgovor.get_data(as_text=True)

    assert 'data-event-id="1"' in stran
    assert 'data-preview="false"' in stran
    assert 'data-guest="true"' in stran

    assert je_skrit(stran, "event-header")
    assert je_skrit(stran, "event-login-message")
    assert "Za oddajo napovedi se prijavi." in stran

    assert "data-auto-open" not in stran
    assert 'id="event-prediction-form"' not in stran
    assert "event-detail.js" in stran

    odgovor = client.get("/api/events/1")
    assert odgovor.status_code == 200

    dogodek = odgovor.get_json()

    assert dogodek["id"] == 1
    assert dogodek["question"] == (
        "Ali bo FERI zmagal na košarkarskem turnirju?"
    )
    assert dogodek["criterion"] == "Uradni rezultat turnirja."
    assert dogodek["my_prediction"] is None
    assert dogodek["balance"] is None

    assert client.get("/dogodki/999").status_code == 404
    assert client.get("/api/events/999").status_code == 404


def test_predogled_napovedi_samo_v_razvojnem_nacinu(client):
    pot = "/dogodki/5?predogled=dogodek"

    assert b'id="event-prediction-form"' not in client.get(pot).data

    client.application.debug = True

    stran = client.get(pot).get_data(as_text=True)

    assert 'id="event-prediction-form"' in stran

    vlozek = element(stran, "event-stake")

    assert 'min="50"' in vlozek
    assert 'max="500"' in vlozek
    assert 'step="50"' in vlozek

    assert 'data-preview="true"' in stran


@pytest.mark.parametrize(("event_id", "status", "message"), [
    (2, "waiting", "Rok za napoved je potekel."),
    (3, "resolved", "Testni vir: obvestilo knjižnice"),
    (4, "cancelled", "Dogodek je razveljavljen."),
])
def test_zaprti_dogodki_ne_prikazejo_obrazca(
    client, event_id, status, message
):
    client.application.debug = True

    response = client.get(
        f"/dogodki/{event_id}?predogled=dogodek"
    )

    assert response.status_code == 200

    stran = response.get_data(as_text=True)

    assert f"event-status--{status}" in stran
    assert message in stran

    assert je_skrit(stran, "event-prediction-form")
    assert not je_skrit(stran, "event-state-message")

    assert 'id="event-login-button"' not in stran

    if status == "resolved":
        assert not je_skrit(stran, "event-result-source")


def test_oddana_napoved_je_vidna_samo_v_predogledu(client):
    client.application.debug = True

    stran = client.get(
        "/dogodki/1?predogled=dogodek"
    ).get_data(as_text=True)

    assert "Sodeluješ" in stran

    assert re.search(
        r'<strong id="existing-answer">\s*NE\s*</strong>',
        stran
    )

    assert re.search(
        r'<strong id="existing-stake">\s*100 TUM\s*</strong>',
        stran
    )

    assert not je_skrit(stran, "event-existing-prediction")
    assert je_skrit(stran, "event-prediction-form")

    odgovor = client.get("/dogodki/1")
    assert odgovor.status_code == 200

    stran = odgovor.get_data(as_text=True)

    assert je_skrit(stran, "event-existing-prediction")

    assert re.search(
        r'<strong id="existing-answer">\s*</strong>',
        stran
    )

    assert re.search(
        r'<strong id="existing-stake">\s*</strong>',
        stran
    )

    assert client.get("/api/events/1").get_json()[
        "my_prediction"
    ] is None


def test_iztek_roka_na_meji(client):
    from app.demo_events import event_state

    rok = datetime.fromisoformat("2027-02-26T17:00:00+00:00")

    assert event_state(
        rok, "open", None, rok - timedelta(seconds=1)
    ) == "open"

    assert event_state(rok, "open", None, rok) == "waiting"

    assert b"event-deadline.js" in client.get("/dogodki/5").data
    assert b"event-deadline.js" in client.get("/dogodki/4").data

    odprt = client.get("/api/events/5").get_json()
    razveljavljen = client.get("/api/events/4").get_json()

    assert odprt["state"] == "open"
    assert razveljavljen["state"] == "cancelled"


def test_ponedeljek_po_lokalnem_casu():
    from app.demo_events import event_state

    for utc in [
        "2026-12-27T23:00:00+00:00",
        "2027-03-28T22:00:00+00:00"
    ]:
        monday = datetime.fromisoformat(utc)
        before = monday - timedelta(seconds=1)

        assert event_state(
            monday, "open", None, before
        ) == "upcoming"

        assert event_state(
            monday + timedelta(hours=1), "open", None, monday
        ) == "open"

        assert event_state(
            before, "open", None, before - timedelta(seconds=1)
        ) == "open"


def test_prihodnji_teden_brez_oddaje(client):
    client.application.debug = True

    odgovor = client.get("/dogodki/11")
    assert odgovor.status_code == 200

    stran = odgovor.get_data(as_text=True)

    assert 'id="event-prediction-form"' not in stran
    assert je_skrit(stran, "event-login-message")
    assert je_skrit(stran, "event-login-button")

    odgovor = client.get("/api/events/11")
    assert odgovor.status_code == 200

    dogodek = odgovor.get_json()

    assert dogodek["state"] == "upcoming"
    assert dogodek["status"] == "open"

    odgovor = client.get(
        "/dogodki/11?predogled=dogodek"
    )

    assert odgovor.status_code == 200

    stran = odgovor.get_data(as_text=True)

    assert "Prihodnji teden" in stran
    assert "event-status--upcoming" in stran
    assert je_skrit(stran, "event-prediction-form")
    assert not je_skrit(stran, "event-state-message")

    assert 'id="event-login-button"' not in stran


def test_kategorije_dogodkov(client):
    from app.database.zacetni_podatki import KATEGORIJE
    from app.demo_events import DEMO_EVENTS, FEATURED_EVENT

    odgovor = client.get("/")
    assert odgovor.status_code == 200

    stran = odgovor.get_data(as_text=True)

    assert {
        event[0] for event in [FEATURED_EVENT, *DEMO_EVENTS]
    } == set(KATEGORIJE)

    for category in KATEGORIJE:
        assert f'data-label="{category}"' in stran


def test_podatki_vseh_dogodkov(client):
    from app.demo_events import (
        DEMO_EVENTS,
        FEATURED_EVENT,
        demo_event_details,
    )

    client.application.debug = True

    for event_id, event in enumerate(
        [FEATURED_EVENT, *DEMO_EVENTS]
    ):
        odgovor = client.get(
            f"/dogodki/{event_id}?predogled=dogodek"
        )

        assert odgovor.status_code == 200

        stran = odgovor.get_data(as_text=True)
        details = demo_event_details(event_id)

        assert event[-1] in stran
        assert details["local_deadline"] <= details["local_start"]

        assert re.search(
            rf'data-deadline\s+datetime="{re.escape(details["deadline"])}"',
            stran
        )

        assert f'datetime="{details["starts_at"]}"' in stran

        assert not je_skrit(stran, "event-header")


def test_lestvica_gost_in_predogled(client):
    assert client.get("/lestvica").status_code == 302

    assert client.get(
        "/lestvica?predogled=lestvica"
    ).status_code == 302

    client.application.debug = True

    stran = client.get(
        "/lestvica?predogled=lestvica"
    ).get_data(as_text=True)

    assert "Tvoja uvrstitev" in stran
    assert stran.count('class="rank-me"') == 1
    assert stran.count('place-5"') == 2
    assert 'place-6"' not in stran
    assert 'place-7"' in stran
    assert 'aria-label="Lestvica"' in stran
    assert 'href="/?predogled=domov#iskanje"' in stran


def test_sezonska_lestvica(client):
    url = "/lestvica?predogled=lestvica&period=season"

    assert client.get(url).status_code == 302

    client.application.debug = True

    season = client.get(url).get_data(as_text=True)

    assert "Sezonska lestvica študentov" in season
    assert "2.750 TUM" in season and "(+750)" in season
    assert "<b>#2</b>" in season
    assert season.index("SaraNovak") < season.index("LukaK")
    assert 'class="rank-me"' in season
    assert "period=week&amp;predogled=lestvica" in season

    week = client.get(
        url.replace("season", "unknown")
    ).get_data(as_text=True)

    assert "Tedenska lestvica študentov" in week
    assert "<b>#5</b>" in week


def test_lestvica_fakultet(client):
    url = "/lestvica?predogled=lestvica&group=faculties&period=week"

    assert client.get(url).status_code == 302

    client.application.debug = True

    page = client.get(url).get_data(as_text=True)

    assert "Sezonska lestvica fakultet" in page
    assert "Tvoja fakulteta" in page and "<b>#2</b>" in page
    assert page.count('class="rank-me"') == 1
    assert "+287,50 TUM" in page and "-62,50 TUM" in page
    assert page.count('place-3"') == 2
    assert 'place-4"' not in page
    assert "Ta teden" not in page
    assert "group=students&amp;period=week&amp;predogled=lestvica" in page


def test_moje_napovedi_in_povezava_na_dogodek(client):
    pot = "/moje-napovedi?predogled=napovedi"

    assert client.get(pot).status_code == 302

    client.application.debug = True

    assert client.get("/moje-napovedi").status_code == 302

    stran = client.get(pot).get_data(as_text=True)

    assert 'href="/dogodki/1?nazaj=moje&amp;predogled=dogodek"' in stran
    assert 'href="/dogodki/5?' not in stran
    assert "Razveljavljena" in stran
    assert "Čaka na izid" in stran

    podrobnosti = client.get(
        "/dogodki/1?nazaj=moje&predogled=dogodek"
    ).get_data(as_text=True)

    assert re.search(
        r'class="event-back"\s+href="/moje-napovedi\?predogled=napovedi"',
        podrobnosti
    )


def test_statistika_ne_steje_neodlocenih_in_razveljavljenih_v_uspesnost():
    from app.demo_events import demo_prediction_stats

    stats = demo_prediction_stats(
        datetime.fromisoformat("2026-12-31T12:00:00+01:00")
    )

    assert stats["active"] == 3 and stats["finished"] == 8
    assert stats["total_predictions"] == 11
    assert stats["success_label"] == "71 %"
    assert stats["profit"] == 750
    assert stats["available_points"] == 1000 + 250 - 50 - 100
    assert sum(change for _, _, change in stats["changes"]) == 750 - 250


def test_prazna_zgodovina(monkeypatch, client):
    from app import demo_events

    monkeypatch.setattr(demo_events, "DEMO_EVENTS", [])

    event = list(demo_events.FEATURED_EVENT)
    event[4] = None

    monkeypatch.setattr(demo_events, "FEATURED_EVENT", event)

    client.application.debug = True

    stran = client.get(
        "/moje-napovedi?predogled=napovedi"
    ).get_data(as_text=True)

    assert "Nisi še oddal nobene napovedi." in stran

    assert re.search(
        r'<dd id="my-success">\s*—\s*</dd>',
        stran
    )

    assert je_skrit(stran, "my-history")
    assert not je_skrit(stran, "my-no-history")

    assert 'href="/?predogled=domov#napovedi"' in stran

    profil = client.get(
        "/?predogled=profil"
    ).get_data(as_text=True)

    assert "Nisi še oddal nobene napovedi." in profil
    assert not je_skrit(profil, "profile-empty")
    assert je_skrit(profil, "profile-history-panel")
    assert "1.000 TUM" in profil

    for period, points in [
        ("week", "1.000"),
        ("season", "2.000")
    ]:
        page = client.get(
            f"/lestvica?predogled=lestvica&period={period}"
        ).get_data(as_text=True)

        assert "Na lestvici imaš začetne točke." in page

        summary = page.split(
            'class="rank-summary">'
        )[1].split('class="rank-heading">')[0]

        assert f"{points} TUM" in summary
        assert "(0)" in summary


@pytest.mark.parametrize(("query", "message"), [
    ("period=week", "Za ta teden še ni rezultatov."),
    ("period=season", "Za to sezono še ni rezultatov."),
    ("group=faculties", "Za to sezono še ni rezultatov."),
])
def test_prazna_lestvica(monkeypatch, client, query, message):
    client.application.debug = True

    monkeypatch.setattr(
        "app.student_rankings",
        lambda user, stats, period: ([], None)
    )

    monkeypatch.setattr(
        "app.faculty_rankings",
        lambda user: ([], None)
    )

    page = client.get(
        f"/lestvica?predogled=lestvica&{query}"
    ).get_data(as_text=True)

    assert message in page
    assert "rank-summary" not in page
    assert "rank-notice" not in page