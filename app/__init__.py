"""Ustvari in nastavi aplikacijo UniPredict."""

import os

from flask import Flask, render_template

from app import models  # noqa: F401  (Alembic mora videti vse tabele)
from app.api import api
from app.database import db, migrate
from app.database.zacetni_podatki import seed_ukaz
from app.services.auth import init_auth


def create_app(database_url=None):
    """Vrne pripravljeno aplikacijo Flask.

    Naslov baze dobi iz spremenljivke DATABASE_URL, testi pa podajo svojega.
    """
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url or os.environ["DATABASE_URL"]
    app.config["SEASON_START"] = "2026-12-21"

    db.init_app(app)
    migrate.init_app(app, db)
    init_auth(app)
    app.cli.add_command(seed_ukaz)
    app.register_blueprint(api)

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
