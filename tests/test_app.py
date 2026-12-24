"""Osnovni testi: stran, API in povezava z bazo."""

import pytest

from app import create_app


@pytest.fixture
def client():
    """Odjemalec z začasno bazo SQLite v pomnilniku."""
    return create_app("sqlite://").test_client()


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
    stran = client.get("/dogodki/1").get_data(as_text=True)
    assert "Ali bo FERI zmagal na košarkarskem turnirju?" in stran
    assert "Za oddajo napovedi se prijavi." in stran
    assert "data-auto-open" not in stran
    assert 'id="event-prediction-form"' not in stran
    assert client.get("/dogodki/999").status_code == 404


def test_predogled_napovedi_samo_v_razvojnem_nacinu(client):
    pot = "/dogodki/5?predogled=dogodek"
    assert b'id="event-prediction-form"' not in client.get(pot).data

    client.application.debug = True
    stran = client.get(pot).get_data(as_text=True)
    assert 'id="event-prediction-form"' in stran
    assert 'min="50" max="500" step="50"' in stran


@pytest.mark.parametrize(("event_id", "status", "message"), [
    (2, "waiting", "Rok za napoved je potekel."),
    (3, "resolved", "Testni vir: obvestilo knjižnice"),
    (4, "cancelled", "Dogodek je razveljavljen."),
])
def test_zaprti_dogodki_ne_prikazejo_obrazca(client, event_id, status, message):
    client.application.debug = True
    response = client.get(f"/dogodki/{event_id}?predogled=dogodek")
    assert response.status_code == 200
    stran = response.get_data(as_text=True)
    assert f"event-status--{status}" in stran
    assert message in stran
    assert 'id="event-prediction-form"' not in stran
    assert "data-login>Prijavi se" not in stran


def test_oddana_napoved_je_vidna_samo_v_predogledu(client):
    client.application.debug = True
    stran = client.get("/dogodki/1?predogled=dogodek").get_data(as_text=True)
    assert "Sodeluješ" in stran
    assert "Tvoja izbira<strong>NE</strong>" in stran
    assert "Vložek<strong>100 TUM</strong>" in stran
    assert 'id="event-prediction-form"' not in stran
    assert "Tvoja izbira" not in client.get("/dogodki/1").get_data(as_text=True)


def test_iztek_roka_na_meji(monkeypatch, client):
    from datetime import datetime, timezone
    from app.demo_events import DEMO_DETAILS, demo_event_details

    rok = "2027-02-26T17:00:00+00:00"
    monkeypatch.setitem(DEMO_DETAILS, 5, (rok, "open", None, None))
    assert demo_event_details(5, datetime(2027, 2, 26, 16, 59, 59, tzinfo=timezone.utc))["state"] == "open"
    assert demo_event_details(5, datetime.fromisoformat(rok))["state"] == "waiting"
    assert b"event-deadline.js" in client.get("/dogodki/5").data
    assert b"event-deadline.js" not in client.get("/dogodki/4").data


def test_kategorije_dogodkov(client):
    from app.database.zacetni_podatki import KATEGORIJE
    from app.demo_events import DEMO_EVENTS, FEATURED_EVENT

    stran = client.get("/").get_data(as_text=True)
    assert {event[0] for event in [FEATURED_EVENT, *DEMO_EVENTS]} == set(KATEGORIJE)
    for category in KATEGORIJE:
        assert f'data-label="{category}"' in stran


def test_podatki_vseh_dogodkov(client):
    from app.demo_events import DEMO_EVENTS, FEATURED_EVENT, demo_event_details

    for event_id, event in enumerate([FEATURED_EVENT, *DEMO_EVENTS]):
        stran = client.get(f"/dogodki/{event_id}").get_data(as_text=True)
        details = demo_event_details(event_id)
        assert event[-1] in stran
        assert details["local_deadline"] <= details["local_start"]
        assert f'data-deadline datetime="{details["deadline"]}"' in stran
        assert f'datetime="{details["starts_at"]}"' in stran
