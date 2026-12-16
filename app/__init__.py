"""Ustvari in nastavi aplikacijo UniPredict."""

from flask import Flask, render_template

from app.api import api


def create_app():
    """Vrne pripravljeno aplikacijo Flask."""
    app = Flask(__name__)
    app.register_blueprint(api)

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
