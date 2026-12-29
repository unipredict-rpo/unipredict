"""Testni podatki za preizkus in predstavitev (naloga 3.1).

Ukaz ``flask --app app testni-podatki`` doda izmišljene študente, dogodke v vseh
stanjih in napovedi zanje. Pred njim mora biti zagnan ``seed``. Vsi študenti so
izmišljeni in imajo e-naslov na domeni ``test.unipredict.local``. Za prijavo
uporabijo isto geslo kot administrator (``ADMIN_PASSWORD``).
"""

import os
import random
from datetime import datetime, timedelta, timezone

import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from app.database import db
from app.models import (
    DA,
    NE,
    STANJE_ODPRT,
    STANJE_RAZVELJAVLJEN,
    STANJE_ZAKLJUCEN,
    VLOGA_ADMIN,
    Category,
    Event,
    Faculty,
    Prediction,
    User,
)
from app.services.scoring import meje_tedna

DOMENA = "test.unipredict.local"

# FNM ima namenoma samo dva študenta, da se vidi, da fakulteta z manj kot tremi
# aktivnimi študenti ni na fakultetni lestvici.
STUDENTI = [
    ("ana_novak", "FERI"), ("luka_kovac", "FERI"), ("eva_mlakar", "FERI"),
    ("jan_horvat", "FERI"), ("nika_kralj", "FERI"),
    ("sara_zupan", "EPF"), ("tim_potocnik", "EPF"), ("maja_vidmar", "EPF"), ("rok_kos", "EPF"),
    ("lara_golob", "FF"), ("nejc_turk", "FF"), ("zala_bizjak", "FF"),
    ("miha_hribar", "FS"), ("tina_kosir", "FS"), ("gal_zajc", "FS"),
    ("pia_rozman", "PF"), ("ziga_kolar", "PF"), ("ema_jereb", "PF"),
    ("vid_kastelic", "FNM"), ("ula_oblak", "FNM"),
]

DOGODKI = [
    ("Fakulteta", "Ali bo pri linearni algebri razpisan dodatni rok?"),
    ("Šport", "Ali bo FERI zmagal na košarkarskem turnirju?"),
    ("Vreme", "Ali bo v Mariboru zapadel sneg?"),
    ("Kultura", "Ali bo študentski koncert razprodan?"),
    ("Študentsko življenje", "Ali bo knjižnica podaljšala odpiralni čas?"),
    ("Fakulteta", "Ali bo na hekatonu sodelovalo vsaj 20 ekip?"),
    ("Šport", "Ali bo ekipa UM osvojila pokal v odbojki?"),
    ("Študentsko življenje", "Ali bodo v menzi ponudili nov veganski meni?"),
    ("Vreme", "Ali bo temperatura v Ljubljani padla pod -5 °C?"),
    ("Kultura", "Ali bo na filmskem večeru več kot 100 obiskovalcev?"),
    ("Fakulteta", "Ali bo prvi rok iz programiranja opravila več kot polovica študentov?"),
    ("Šport", "Ali bo na tekaškem dnevu sodelovalo več kot 300 študentov?"),
    ("Študentsko življenje", "Ali bo študentski dom dobil nove pralne stroje?"),
]

ZASTAVKI = [50, 100, 150, 200, 250, 300]


def _dogodek(vprasanje, kategorija, rok, admin, stanje, izid):
    return Event(
        question=vprasanje,
        criterion="DA, če se dogodek zgodi po uradnem viru. Sicer NE.",
        category=kategorija,
        deadline=rok,
        starts_at=rok + timedelta(hours=2),
        status=stanje,
        result=izid,
        result_source="Testni podatek." if izid else None,
        creator=admin,
        created_at=rok - timedelta(days=5),
    )


def napolni_testne_podatke(geslo, zdaj=None):
    """Doda testne študente, dogodke in napovedi. Vrne število dodanih vrstic po tabelah.

    Dogodki pretekla dva tedna so zaključeni ali razveljavljeni, dogodki od zdaj
    naprej so odprti. Vsak študent v enem tednu zastavi največ 900 TUM, zato
    stanje točk nikoli ne pade pod nič.
    """
    zdaj = zdaj or datetime.now(timezone.utc)
    nakljucno = random.Random(2026)  # vedno enaki podatki

    admin = db.session.scalar(db.select(User).filter_by(role=VLOGA_ADMIN))
    fakultete = {f.short_name: f for f in db.session.scalars(db.select(Faculty))}
    kategorije = {k.name: k for k in db.session.scalars(db.select(Category))}
    if admin is None or not fakultete or not kategorije:
        raise click.ClickException("Najprej zaženi: flask --app app seed")

    if db.session.scalar(db.select(User).filter(User.email.endswith("@" + DOMENA))) is not None:
        raise click.ClickException("Testni podatki že obstajajo.")

    zgoscenka = generate_password_hash(geslo)
    studenti = [
        User(
            email=f"{vzdevek}@{DOMENA}",
            username=vzdevek,
            password_hash=zgoscenka,
            faculty=fakultete[kratica],
        )
        for vzdevek, kratica in STUDENTI
    ]

    # Pretekla tedna: v vsakem trije zaključeni in en razveljavljen dogodek, rok v sredo.
    zacetek_tedna, konec_tedna = meje_tedna(zdaj)
    dogodki_po_tednih = []
    vprasanja = iter(DOGODKI)
    for tednov_nazaj in (2, 1):
        sreda = zacetek_tedna - timedelta(weeks=tednov_nazaj) + timedelta(days=2, hours=17)
        tedenski = []
        for i in range(4):
            kategorija, vprasanje = next(vprasanja)
            rok = sreda + timedelta(hours=i)
            if i == 3:
                stanje, izid = STANJE_RAZVELJAVLJEN, None
            else:
                stanje, izid = STANJE_ZAKLJUCEN, nakljucno.choice([DA, NE])
            tedenski.append(_dogodek(vprasanje, kategorije[kategorija], rok, admin, stanje, izid))
        dogodki_po_tednih.append(tedenski)

    # Odprti dogodki: nekateri imajo rok še ta teden, nekateri šele naslednji.
    odprti = []
    for zamik, (kategorija, vprasanje) in zip([6, 24, 48, 120, 216], vprasanja):
        rok = zdaj + timedelta(hours=zamik)
        odprti.append(_dogodek(vprasanje, kategorije[kategorija], rok, admin, STANJE_ODPRT, None))

    # Napovedi: v vsakem preteklem tednu vsak študent napove 2 ali 3 dogodke.
    napovedi = []
    for tedenski in dogodki_po_tednih:
        for student in studenti:
            for dogodek in nakljucno.sample(tedenski, nakljucno.choice([2, 3])):
                napovedi.append(Prediction(
                    user=student,
                    event=dogodek,
                    answer=nakljucno.choice([DA, NE]),
                    stake=nakljucno.choice(ZASTAVKI),
                    created_at=dogodek.deadline - timedelta(days=1),
                ))

    # Ta teden: polovica študentov je že napovedala en odprt dogodek z rokom ta teden.
    letosnji = [d for d in odprti if d.deadline < konec_tedna]
    if letosnji:
        for student in studenti[::2]:
            dogodek = nakljucno.choice(letosnji)
            napovedi.append(Prediction(
                user=student,
                event=dogodek,
                answer=nakljucno.choice([DA, NE]),
                stake=nakljucno.choice(ZASTAVKI),
                created_at=min(zdaj, dogodek.deadline) - timedelta(minutes=30),
            ))

    vsi_dogodki = [d for tedenski in dogodki_po_tednih for d in tedenski] + odprti
    db.session.add_all(studenti + vsi_dogodki + napovedi)
    db.session.commit()
    return {"studentov": len(studenti), "dogodkov": len(vsi_dogodki), "napovedi": len(napovedi)}


@click.command("testni-podatki")
@with_appcontext
def testni_podatki_ukaz():
    """Doda izmišljene študente, dogodke in napovedi za preizkus in predstavitev."""
    geslo = os.environ.get("ADMIN_PASSWORD")
    if not geslo:
        raise click.ClickException("V datoteki .env manjka ADMIN_PASSWORD.")

    stevilo = napolni_testne_podatke(geslo)
    click.echo(
        f"Dodano: {stevilo['studentov']} študentov, {stevilo['dogodkov']} dogodkov, "
        f"{stevilo['napovedi']} napovedi."
    )
