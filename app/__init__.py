"""Ustvari in nastavi aplikacijo UniPredict."""

import os

from flask import Flask, abort, redirect, render_template, request, url_for
from flask_login import current_user

from app.demo_rankings import (
    DEMO_FACULTY,
    DEMO_USERNAME,
    faculty_rankings,
    student_rankings,
)

from app import models  # noqa: F401  (Alembic mora videti vse tabele)
from app.api import api
from app.database import db, migrate
from app.database.zacetni_podatki import seed_ukaz
from app.database.poizvedbe import get_categories, get_event
from app.services.auth import admin_required, init_auth
from app.demo_events import (
    DEMO_EVENTS,
    FEATURED_EVENT,
    demo_event_details,
    demo_prediction_stats,
)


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

    def is_admin():
        return (
            current_user.is_authenticated
            and current_user.role == models.VLOGA_ADMIN
        )

    def is_preview(*pages):
        return (
            app.debug
            and not current_user.is_authenticated
            and request.args.get("predogled") in pages
        )

    @app.context_processor
    def student_preview():
        preview = is_preview(
            "domov",
            "profil",
            "dogodek",
            "lestvica",
            "napovedi",
        )

        if not preview:
            return {}

        stats = demo_prediction_stats()

        return dict(
            prediction_stats=stats,
            balance_text=f"{stats['available_points']:,} TUM".replace(",", "."),
        )

    @app.context_processor
    def display_user():
        return dict(
            username=DEMO_USERNAME if not current_user.is_authenticated else "",
            faculty_label=DEMO_FACULTY if not current_user.is_authenticated else "",
            is_admin=is_admin(),
        )

    @app.get("/")
    def index():
        if is_admin() and request.args.get("predogled") == "profil":
            return redirect(url_for("administration"))

        personal = None

        if is_preview("profil"):
            _, personal = student_rankings(
                current_user,
                demo_prediction_stats(),
            )

        if is_preview("domov", "profil"):
            return render_template(
                "index.html",
                personal=personal,
                predictions=DEMO_EVENTS,
                featured=demo_event_details(0),
                event_details=[
                    demo_event_details(i)
                    for i in range(1, len(DEMO_EVENTS) + 1)
                ],
            )

        return render_template("index.html")

    @app.get("/dogodki/<int:event_id>")
    def event_detail(event_id):
        if is_preview("dogodek"):
            if event_id > len(DEMO_EVENTS):
                abort(404)

            event = (
                FEATURED_EVENT
                if event_id == 0
                else DEMO_EVENTS[event_id - 1]
            )

            return render_template(
                "event_detail.html",
                event=event,
                details=demo_event_details(event_id),
            )

        if not 0 < event_id <= 2147483647:
            abort(404)

        if get_event(event_id) is None:
            abort(404)

        return render_template("event_detail.html")

    @app.get("/moje-napovedi")
    def my_predictions():
        preview = is_preview("napovedi")

        if not current_user.is_authenticated and not preview:
            return redirect(url_for("index"))

        if is_admin():
            return redirect(url_for("administration"))

        return render_template(
            "my_predictions.html",
            preview=preview,
        )

    @app.get("/administracija")
    @admin_required
    def administration():
        return render_template(
            "administration.html",
            categories=get_categories(),
        )

    @app.get("/lestvica")
    def leaderboard():
        preview = is_preview("lestvica")

        if not current_user.is_authenticated and not preview:
            return redirect(url_for("index"))

        period = "season" if request.args.get("period") == "season" else "week"
        faculties = request.args.get("group") == "faculties"

        rows = []
        personal = None

        if preview:
            if faculties:
                rows, personal = faculty_rankings(current_user)
            else:
                rows, personal = student_rankings(
                    current_user,
                    demo_prediction_stats(),
                    period,
                )

        return render_template(
            "leaderboard.html",
            rows=rows,
            personal=personal,
            preview=preview,
            period=period,
            faculties=faculties,
        )

    return app