"""Statistika in zgodovina napovedi študentov (naloga 3.4)."""

from datetime import datetime, timedelta, timezone

from app.database.poizvedbe import list_user_predictions
from app.models import (
    DA,
    NE,
    STANJE_RAZVELJAVLJEN,
    STANJE_ZAKLJUCEN,
)
from app.services.events import v_utc
from app.services.leaderboards import lestvica_studentov
from app.services.scoring import (
    CASOVNI_PAS,
    ZACETNE_TEDENSKE_TOCKE,
    dobicek_napovedi,
    meje_sezone,
    meje_tedna,
    sprememba_stanja,
)


def _status_napovedi(napoved):
    """Vrne stanje posamezne napovedi za prikaz na profilu."""
    dogodek = napoved.event

    if dogodek.status == STANJE_RAZVELJAVLJEN:
        return "cancelled"

    if (
        dogodek.status != STANJE_ZAKLJUCEN
        or dogodek.result not in (DA, NE)
    ):
        return "pending"

    if napoved.answer == dogodek.result:
        return "correct"

    return "incorrect"


def _dobicek(napoved):
    """Vrne neto dobiček ali izgubo posamezne napovedi."""
    return dobicek_napovedi(
        napoved.answer,
        napoved.stake,
        napoved.event.status,
        napoved.event.result,
    )


def _sprememba(napoved):
    """Vrne vpliv napovedi na razpoložljivo stanje."""
    return sprememba_stanja(
        napoved.answer,
        napoved.stake,
        napoved.event.status,
        napoved.event.result,
    )


def _napovedi_v_obdobju(napovedi, od, do):
    """Izbere napovedi glede na rok dogodka v obdobju [od, do)."""
    return [
        napoved
        for napoved in napovedi
        if od <= v_utc(napoved.event.deadline) < do
    ]


def _statistika_napovedi(napovedi):
    """Izračuna uspešnost in število napovedi."""
    stevci = {
        "correct": 0,
        "incorrect": 0,
        "pending": 0,
        "cancelled": 0,
    }

    for napoved in napovedi:
        stevci[_status_napovedi(napoved)] += 1

    zakljucene = stevci["correct"] + stevci["incorrect"]

    uspesnost = (
        round(100 * stevci["correct"] / zakljucene, 2)
        if zakljucene
        else None
    )

    return {
        "total_predictions": len(napovedi),
        "correct_predictions": stevci["correct"],
        "incorrect_predictions": stevci["incorrect"],
        "pending_predictions": stevci["pending"],
        "cancelled_predictions": stevci["cancelled"],
        "resolved_predictions": zakljucene,
        "success_percent": uspesnost,
        "profit": sum(_dobicek(n) for n in napovedi),
    }


def _iso_utc(cas):
    """Pretvori čas v obliko ISO 8601 za API."""
    return v_utc(cas).isoformat().replace("+00:00", "Z")


def _zgodovina(napovedi):
    """Pripravi zgodovino napovedi, najnovejše najprej."""
    return [
        {
            "id": napoved.id,
            "event_id": napoved.event_id,
            "question": napoved.event.question,
            "answer": napoved.answer,
            "stake": napoved.stake,
            "result": napoved.event.result,
            "event_status": napoved.event.status,
            "status": _status_napovedi(napoved),
            "profit": _dobicek(napoved),
            "balance_change": _sprememba(napoved),
            "created_at": _iso_utc(napoved.created_at),
            "deadline": _iso_utc(napoved.event.deadline),
        }
        for napoved in napovedi
    ]


def zgodovina_napovedi(user_id: int) -> list[dict]:
    """Vrne zgodovino vseh napovedi izbranega študenta."""
    return _zgodovina(list_user_predictions(user_id))


def _zgodovina_tednov(napovedi, zacetek, stevilo_tednov):
    """Pripravi tedenske izračune za graf stanja točk."""
    tedni = []
    lokalni_zacetek = zacetek.astimezone(CASOVNI_PAS)

    for indeks in range(stevilo_tednov):
        od = lokalni_zacetek + timedelta(weeks=indeks)
        do = od + timedelta(weeks=1)

        od_utc = od.astimezone(timezone.utc)
        do_utc = do.astimezone(timezone.utc)

        tedenske_napovedi = _napovedi_v_obdobju(
            napovedi, od_utc, do_utc
        )

        dobicek = sum(
            _dobicek(n) for n in tedenske_napovedi
        )

        sprememba = sum(
            _sprememba(n) for n in tedenske_napovedi
        )

        tedni.append({
            "week": indeks + 1,
            "start": _iso_utc(od_utc),
            "end": _iso_utc(do_utc),
            "available_points": (
                ZACETNE_TEDENSKE_TOCKE + sprememba
            ),
            "points": ZACETNE_TEDENSKE_TOCKE + dobicek,
            "profit": dobicek,
        })

    return tedni


def _mesto_na_lestvici(user_id, obdobje, cas):
    """Vrne mesto študenta na izbrani lestvici."""
    for vrstica in lestvica_studentov(obdobje, cas):
        if vrstica["user_id"] == user_id:
            return vrstica["rank"]

    return None


def statistika_studenta(
    user_id: int,
    cas: datetime | None = None,
) -> dict:
    """Vrne podatke za statistiko in zgodovino na profilu."""
    if cas is None:
        cas = datetime.now(timezone.utc)

    zacetek_tedna, konec_tedna = meje_tedna(cas)

    zacetek_sezone, konec_sezone, stevilo_tednov = (
        meje_sezone(cas)
    )

    napovedi = list_user_predictions(user_id)

    tedenske_napovedi = _napovedi_v_obdobju(
        napovedi, zacetek_tedna, konec_tedna
    )

    sezonske_napovedi = _napovedi_v_obdobju(
        napovedi, zacetek_sezone, konec_sezone
    )

    vse = _statistika_napovedi(napovedi)
    teden = _statistika_napovedi(tedenske_napovedi)
    sezona = _statistika_napovedi(sezonske_napovedi)

    stanje = ZACETNE_TEDENSKE_TOCKE + sum(
        _sprememba(n) for n in tedenske_napovedi
    )

    teden["available_points"] = stanje
    teden["points"] = (
        ZACETNE_TEDENSKE_TOCKE + teden["profit"]
    )
    teden["rank"] = _mesto_na_lestvici(
        user_id, "week", cas
    )

    sezona["points"] = (
        ZACETNE_TEDENSKE_TOCKE * stevilo_tednov
        + sezona["profit"]
    )
    sezona["rank"] = _mesto_na_lestvici(
        user_id, "season", cas
    )

    return {
        "user_id": user_id,
        "available_points": stanje,
        "total_predictions": vse["total_predictions"],
        "success_percent": vse["success_percent"],
        "overall": vse,
        "week": teden,
        "season": sezona,
        "weekly_history": _zgodovina_tednov(
            napovedi,
            zacetek_sezone,
            stevilo_tednov,
        ),
        "history": _zgodovina(napovedi),
    }