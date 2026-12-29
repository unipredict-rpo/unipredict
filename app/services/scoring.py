"""Izračun točk v igri UniPredict."""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from flask import current_app

from app.database.poizvedbe import list_user_predictions_between
from app.models import (
    DA,
    NE,
    STANJE_RAZVELJAVLJEN,
    STANJE_ZAKLJUCEN,
)


ZACETNE_TEDENSKE_TOCKE = 1000
CASOVNI_PAS = ZoneInfo("Europe/Ljubljana")
TRAJANJE_SEZONE = 4


def meje_tedna(cas: datetime) -> tuple[datetime, datetime]:
    """Vrne začetek in konec slovenskega tedna v UTC."""
    if cas.utcoffset() is None:
        raise ValueError("Čas mora vsebovati časovni pas.")

    lokalni_cas = cas.astimezone(CASOVNI_PAS)

    ponedeljek = lokalni_cas.date() - timedelta(
        days=lokalni_cas.weekday()
    )

    naslednji_ponedeljek = ponedeljek + timedelta(days=7)

    zacetek = datetime.combine(
        ponedeljek, time.min, tzinfo=CASOVNI_PAS
    )

    konec = datetime.combine(
        naslednji_ponedeljek, time.min, tzinfo=CASOVNI_PAS
    )

    return (
        zacetek.astimezone(timezone.utc),
        konec.astimezone(timezone.utc),
    )


def dobicek_napovedi(
    answer: str,
    stake: int,
    status: str,
    result: str | None,
) -> int:
    """Vrne dobiček ali izgubo napovedi za lestvico."""
    if status != STANJE_ZAKLJUCEN or result not in (DA, NE):
        return 0

    if answer == result:
        return stake

    return -stake


def sprememba_stanja(
    answer: str,
    stake: int,
    status: str,
    result: str | None,
) -> int:
    """Vrne vpliv napovedi na razpoložljive točke."""
    if status == STANJE_RAZVELJAVLJEN:
        return 0

    if status == STANJE_ZAKLJUCEN and result in (DA, NE):
        return dobicek_napovedi(
            answer, stake, status, result
        )

    return -stake


def _napovedi_v_obdobju(
    user_id: int,
    zacetek: datetime,
    konec: datetime,
):
    """Pridobi podatke napovedi za izračun točk."""
    napovedi = list_user_predictions_between(
        user_id, zacetek, konec
    )

    return [
        (
            napoved.answer,
            napoved.stake,
            napoved.event.status,
            napoved.event.result,
        )
        for napoved in napovedi
    ]


def stanje_tock(
    user_id: int,
    cas: datetime | None = None,
) -> int:
    """Vrne razpoložljive točke študenta v izbranem tednu."""
    if cas is None:
        cas = datetime.now(timezone.utc)

    zacetek, konec = meje_tedna(cas)

    napovedi = _napovedi_v_obdobju(
        user_id, zacetek, konec
    )

    stanje = ZACETNE_TEDENSKE_TOCKE

    for answer, stake, status, result in napovedi:
        stanje += sprememba_stanja(
            answer, stake, status, result
        )

    return stanje


def tedenski_dobicek(
    user_id: int,
    cas: datetime | None = None,
) -> int:
    """Vrne tedenski dobiček ali izgubo za lestvico."""
    if cas is None:
        cas = datetime.now(timezone.utc)

    zacetek, konec = meje_tedna(cas)

    napovedi = _napovedi_v_obdobju(
        user_id, zacetek, konec
    )

    return sum(
        dobicek_napovedi(answer, stake, status, result)
        for answer, stake, status, result in napovedi
    )


def tedenske_tocke(
    user_id: int,
    cas: datetime | None = None,
) -> int:
    """Vrne tedenske točke študenta na lestvici."""
    return (
        ZACETNE_TEDENSKE_TOCKE
        + tedenski_dobicek(user_id, cas)
    )


def _obdobje_sezone(
    cas: datetime,
) -> tuple[datetime, datetime, int]:
    """Vrne meje sezone in število začetih tednov."""
    if cas.utcoffset() is None:
        raise ValueError("Čas mora vsebovati časovni pas.")

    zacetni_datum = date.fromisoformat(
        current_app.config["SEASON_START"]
    )

    if zacetni_datum.weekday() != 0:
        raise ValueError(
            "Sezona se mora začeti v ponedeljek."
        )

    lokalni_datum = cas.astimezone(CASOVNI_PAS).date()

    dnevi = (lokalni_datum - zacetni_datum).days

    stevilo_tednov = max(
        0,
        min(TRAJANJE_SEZONE, dnevi // 7 + 1),
    )

    zacetek = datetime.combine(
        zacetni_datum,
        time.min,
        tzinfo=CASOVNI_PAS,
    )

    konec = zacetek + timedelta(weeks=stevilo_tednov)

    return (
        zacetek.astimezone(timezone.utc),
        konec.astimezone(timezone.utc),
        stevilo_tednov,
    )


def skupni_rezultat_sezone(
    user_id: int,
    cas: datetime | None = None,
) -> int:
    """Vrne skupni dobiček ali izgubo študenta v sezoni."""
    if cas is None:
        cas = datetime.now(timezone.utc)

    zacetek, konec, _ = _obdobje_sezone(cas)

    napovedi = _napovedi_v_obdobju(
        user_id, zacetek, konec
    )

    return sum(
        dobicek_napovedi(answer, stake, status, result)
        for answer, stake, status, result in napovedi
    )


def sezonske_tocke(
    user_id: int,
    cas: datetime | None = None,
) -> int:
    """Vrne skupno število točk na sezonski lestvici."""
    if cas is None:
        cas = datetime.now(timezone.utc)

    _, _, stevilo_tednov = _obdobje_sezone(cas)

    return (
        ZACETNE_TEDENSKE_TOCKE * stevilo_tednov
        + skupni_rezultat_sezone(user_id, cas)
    )


def meje_sezone(
    cas: datetime,
) -> tuple[datetime, datetime, int]:
    """Vrne meje sezone in število začetih tednov."""
    return _obdobje_sezone(cas)