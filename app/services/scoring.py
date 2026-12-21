"""Izračun točk v igri UniPredict."""

ZACETNE_TEDENSKE_TOCKE = 1000


def stanje_tock(user_id: int) -> int:
    """Vrne razpoložljivo stanje točk študenta.

    Začasna implementacija za razvoj oddaje napovedi.
    Pravi izračun iz podatkovne baze sledi v nalogi #23.
    """
    return ZACETNE_TEDENSKE_TOCKE