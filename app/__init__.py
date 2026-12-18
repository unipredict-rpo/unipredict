"""Ustvari in nastavi aplikacijo UniPredict."""

import os

from flask import Flask, render_template

from app.api import api
from app.database import db


def create_app(database_url=None):
    """Vrne pripravljeno aplikacijo Flask.

    Naslov baze dobi iz spremenljivke DATABASE_URL, testi pa podajo svojega.
    """
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url or os.environ["DATABASE_URL"]

    db.init_app(app)
    app.register_blueprint(api)

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
