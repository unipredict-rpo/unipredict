"""Začetni podatki: fakultete, kategorije in prvi administrator.

Zaženeš jih z ukazom ``flask --app app seed``. Ukaz lahko poženeš večkrat,
podatkov ne podvoji.
"""

import os

import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from app.database import db
from app.models import VLOGA_ADMIN, Category, Faculty, User

FAKULTETE = [
    ("Ekonomsko-poslovna fakulteta", "EPF"),
    ("Fakulteta za elektrotehniko, računalništvo in informatiko", "FERI"),
    ("Fakulteta za energetiko", "FE"),
    ("Fakulteta za gradbeništvo, prometno inženirstvo in arhitekturo", "FGPA"),
    ("Fakulteta za kemijo in kemijsko tehnologijo", "FKKT"),
    ("Fakulteta za kmetijstvo in biosistemske vede", "FKBV"),
    ("Fakulteta za logistiko", "FL"),
    ("Fakulteta za naravoslovje in matematiko", "FNM"),
    ("Fakulteta za organizacijske vede", "FOV"),
    ("Fakulteta za strojništvo", "FS"),
    ("Fakulteta za turizem", "FT"),
    ("Fakulteta za varnostne vede", "FVV"),
    ("Fakulteta za zdravstvene vede", "FZV"),
    ("Filozofska fakulteta", "FF"),
    ("Medicinska fakulteta", "MF"),
    ("Pedagoška fakulteta", "PEF"),
    ("Pravna fakulteta", "PF"),
]

KATEGORIJE = ["Fakulteta", "Študentsko življenje", "Šport", "Vreme", "Kultura"]

ADMIN_EMAIL = "admin@unipredict.local"
ADMIN_USERNAME = "admin"


def napolni_bazo(admin_geslo):
    """Doda manjkajoče fakultete, kategorije in administratorja.

    Vrne število novih vrstic.
    """
    novih = 0

    for ime, kratica in FAKULTETE:
        if db.session.scalar(db.select(Faculty).filter_by(short_name=kratica)) is None:
            db.session.add(Faculty(name=ime, short_name=kratica))
            novih += 1

    for ime in KATEGORIJE:
        if db.session.scalar(db.select(Category).filter_by(name=ime)) is None:
            db.session.add(Category(name=ime))
            novih += 1

    if db.session.scalar(db.select(User).filter_by(username=ADMIN_USERNAME)) is None:
        db.session.add(
            User(
                email=ADMIN_EMAIL,
                username=ADMIN_USERNAME,
                password_hash=generate_password_hash(admin_geslo),
                role=VLOGA_ADMIN,
            )
        )
        novih += 1

    db.session.commit()
    return novih


@click.command("seed")
@with_appcontext
def seed_ukaz():
    """Ustvari fakultete, kategorije in prvega administratorja."""
    admin_geslo = os.environ.get("ADMIN_PASSWORD")
    if not admin_geslo:
        raise click.ClickException("V datoteki .env manjka ADMIN_PASSWORD.")

    novih = napolni_bazo(admin_geslo)
    click.echo(f"Začetni podatki so pripravljeni, novih vrstic: {novih}.")
