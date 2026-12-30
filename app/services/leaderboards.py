"""Lestvici študentov in fakultet v igri UniPredict."""

from collections import defaultdict
from datetime import datetime, timezone
from fractions import Fraction

from app.database.leaderboard_queries import (
    list_predictions_for_leaderboard,
    list_students_for_leaderboard,
)
from app.services.scoring import (
    ZACETNE_TEDENSKE_TOCKE,
    dobicek_napovedi,
    meje_sezone,
    meje_tedna,
)


MIN_STUDENTOV_FAKULTETE = 3


def _rezultati_obdobja(od, do):
    """Izračuna dobiček in število napovedi vsakega študenta."""
    dobicki = defaultdict(int)
    stevilo_napovedi = defaultdict(int)

    napovedi = list_predictions_for_leaderboard(
        od, do
    )

    for user_id, answer, stake, status, result in napovedi:
        dobicki[user_id] += dobicek_napovedi(
            answer, stake, status, result
        )

        stevilo_napovedi[user_id] += 1

    return dobicki, stevilo_napovedi


def _doloci_mesta(vrstice, kljuc):
    """Določi mesta po sistemu 1, 2, 2, 4."""
    prejsnja_vrednost = None
    mesto = 0

    for indeks, vrstica in enumerate(vrstice, start=1):
        vrednost = vrstica[kljuc]

        if indeks == 1 or vrednost != prejsnja_vrednost:
            mesto = indeks

        vrstica["rank"] = mesto
        prejsnja_vrednost = vrednost

    return vrstice


def lestvica_studentov(
    obdobje: str = "week",
    cas: datetime | None = None,
) -> list[dict]:
    """Vrne tedensko ali sezonsko lestvico študentov."""
    if cas is None:
        cas = datetime.now(timezone.utc)

    if obdobje == "week":
        od, do = meje_tedna(cas)
        zacetne_tocke = ZACETNE_TEDENSKE_TOCKE

    elif obdobje == "season":
        od, do, stevilo_tednov = meje_sezone(cas)

        zacetne_tocke = (
            ZACETNE_TEDENSKE_TOCKE * stevilo_tednov
        )

    else:
        raise ValueError(
            "Obdobje mora biti week ali season."
        )

    dobicki, _ = _rezultati_obdobja(od, do)

    vrstice = []

    for (
        user_id,
        username,
        faculty_id,
        faculty_name,
        faculty_short_name,
    ) in list_students_for_leaderboard():

        dobicek = dobicki[user_id]

        vrstice.append({
            "user_id": user_id,
            "username": username,
            "faculty_id": faculty_id,
            "faculty_name": faculty_name,
            "faculty_short_name": faculty_short_name,
            "points": zacetne_tocke + dobicek,
            "profit": dobicek,
        })

    vrstice.sort(
        key=lambda vrstica: (
            -vrstica["points"],
            vrstica["username"].casefold(),
            vrstica["user_id"],
        )
    )

    return _doloci_mesta(vrstice, "points")


def lestvica_fakultet(
    cas: datetime | None = None,
) -> list[dict]:
    """Vrne fakultete po povprečnem sezonskem dobičku."""
    if cas is None:
        cas = datetime.now(timezone.utc)

    od, do, _ = meje_sezone(cas)

    dobicki, stevilo_napovedi = _rezultati_obdobja(
        od, do
    )

    fakultete = {}

    for (
        user_id,
        _username,
        faculty_id,
        faculty_name,
        faculty_short_name,
    ) in list_students_for_leaderboard():

        if faculty_id is None:
            continue

        if stevilo_napovedi[user_id] == 0:
            continue

        if faculty_id not in fakultete:
            fakultete[faculty_id] = {
                "faculty_id": faculty_id,
                "faculty_name": faculty_name,
                "faculty_short_name": faculty_short_name,
                "active_students": 0,
                "_total_profit": 0,
            }

        fakulteta = fakultete[faculty_id]

        fakulteta["active_students"] += 1
        fakulteta["_total_profit"] += dobicki[user_id]

    vrstice = []

    for fakulteta in fakultete.values():
        stevilo = fakulteta["active_students"]

        if stevilo < MIN_STUDENTOV_FAKULTETE:
            continue

        fakulteta["average_profit"] = Fraction(
            fakulteta.pop("_total_profit"),
            stevilo,
        )

        vrstice.append(fakulteta)

    vrstice.sort(
        key=lambda vrstica: (
            -vrstica["average_profit"],
            vrstica["faculty_short_name"].casefold(),
            vrstica["faculty_id"],
        )
    )

    _doloci_mesta(vrstice, "average_profit")

    for vrstica in vrstice:
        vrstica["average_profit"] = float(
            vrstica["average_profit"]
        )

    return vrstice