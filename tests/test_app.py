"""Osnovna testa: stran in API se odzivata."""

from app import create_app


def test_zacetna_stran():
    odgovor = create_app().test_client().get("/")
    assert odgovor.status_code == 200
    assert "UniPredict" in odgovor.get_data(as_text=True)


def test_health():
    odgovor = create_app().test_client().get("/api/health")
    assert odgovor.status_code == 200
    assert odgovor.get_json() == {"status": "ok"}
