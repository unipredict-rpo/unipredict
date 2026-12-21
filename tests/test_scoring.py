"""Testi izračuna točk."""

import pytest

from app.services.scoring import stanje_tock


@pytest.mark.parametrize("user_id", [1, 2, 3])
def test_zacasno_stanje_tock(user_id):
    """Začasna funkcija vrne 1000 TUM za vsakega študenta."""
    assert stanje_tock(user_id) == 1000