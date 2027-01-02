"""Ustvari in nastavi aplikacijo UniPredict."""

import os
from datetime import datetime, timezone

from flask import Flask, abort, g, redirect, render_template, request, url_for
from flask_login import current_user

from app.demo_rankings import DEMO_FACULTY, DEMO_USERNAME, faculty_rankings, student_rankings

from app import models  # noqa: F401  (Alembic mora videti vse tabele)
from app.api import api
from app.database import db, migrate
from app.database.zacetni_podatki import seed_ukaz
from app.database.poizvedbe import get_categories, list_user_predictions
from app.services.auth import admin_required, init_auth
from app.services.leaderboards import lestvica_studentov, lestvica_fakultet
from app.services.statistics import statistika_studenta
from app.demo_events import (
    DEMO_EVENTS, FEATURED_EVENT, demo_event_details,
    demo_prediction_stats, event_state,
)
from app.services.event_views import (
    pripravi_dogodke,
    pripravi_podrobnosti
)
from app.services.scoring import stanje_tock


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
        return current_user.is_authenticated and current_user.role == models.VLOGA_ADMIN

    def student_stats():
        if "prediction_stats" not in g:
            if current_user.is_authenticated and current_user.role == models.VLOGA_STUDENT:
                stats = statistika_studenta(current_user.id)

                napovedi = list_user_predictions(current_user.id)

                dogodki = {
                    napoved.event_id: napoved.event
                    for napoved in napovedi
                }

                zdaj = datetime.now(timezone.utc)

                for row in stats["history"]:
                    dogodek = dogodki[row["event_id"]]

                    row["category"] = dogodek.category.name

                    row["state"] = event_state(
                        datetime.fromisoformat(
                            row["deadline"].replace("Z", "+00:00")
                        ),
                        dogodek.status,
                        dogodek.result,
                        zdaj,
                    )

                g.prediction_stats = stats

            else:
                g.prediction_stats = demo_prediction_stats()

        return g.prediction_stats

    @app.context_processor
    def student_preview():
        preview = (
            app.debug
            and not current_user.is_authenticated
            and request.args.get("predogled") in {
                "domov", "profil", "dogodek", "lestvica", "napovedi"
            }
        )

        if is_admin() or not (current_user.is_authenticated or preview):
            return {}

        stats = student_stats()

        return dict(
            prediction_stats=stats,
            balance_text=f"{stats['available_points']:,} TUM".replace(",", ".")
        )

    @app.context_processor
    def display_user():
        if not current_user.is_authenticated:
            return dict(
                username=DEMO_USERNAME,
                faculty_label=DEMO_FACULTY
            )

        faculty = current_user.user.faculty

        return dict(
            username=current_user.username,
            is_admin=is_admin(),
            faculty_label=faculty.short_name if faculty else ""
        )

    @app.get("/")
    def index():
        if is_admin() and request.args.get("predogled") == "profil":
            return redirect(url_for("administration"))

        personal = None

        if request.args.get("predogled") == "profil":
            if current_user.is_authenticated:
                rows = lestvica_studentov("week")

                personal = next(
                    (
                        row for row in rows
                        if row["user_id"] == current_user.id
                    ),
                    None
                )

            elif app.debug:
                _, personal = student_rankings(
                    current_user, student_stats()
                )

        preview = (
            app.debug
            and not current_user.is_authenticated
            and request.args.get("predogled") in {"domov", "profil"}
        )

        if preview:
            return render_template(
                "index.html",
                personal=personal,
                predictions=DEMO_EVENTS,
                featured=demo_event_details(0),
                event_details=[
                    demo_event_details(i)
                    for i in range(1, len(DEMO_EVENTS) + 1)
                ]
            )

        user_id = None

        if current_user.is_authenticated and not is_admin():
            user_id = current_user.id

        predictions, event_details = pripravi_dogodke(user_id)

        return render_template(
            "index.html",
            personal=personal,
            predictions=predictions,
            featured=event_details[0] if event_details else None,
            featured_event=predictions[0] if predictions else None,
            event_details=event_details
        )

    @app.get("/dogodki/<int:event_id>")
    def event_detail(event_id):
        preview = (
            app.debug
            and not current_user.is_authenticated
            and request.args.get("predogled") == "dogodek"
        )

        if preview:
            if event_id > len(DEMO_EVENTS):
                abort(404)

            event = FEATURED_EVENT if event_id == 0 else DEMO_EVENTS[event_id - 1]

            return render_template(
                "event_detail.html",
                event=event,
                details=demo_event_details(event_id)
            )

        if not 0 < event_id <= 2147483647:
            abort(404)

        user_id = None
        balance = None

        if current_user.is_authenticated and not is_admin():
            user_id = current_user.id
            balance = stanje_tock(user_id)

        podatki = pripravi_podrobnosti(event_id, user_id)

        if podatki is None:
            abort(404)

        event, details = podatki

        return render_template(
            "event_detail.html",
            event=event,
            details=details,
            balance=balance
        )

    @app.get("/moje-napovedi")
    def my_predictions():
        preview = (
            app.debug
            and not current_user.is_authenticated
            and request.args.get("predogled") == "napovedi"
        )

        if not current_user.is_authenticated and not preview:
            return redirect(url_for("index"))

        if is_admin():
            return redirect(url_for("administration"))

        return render_template(
            "my_predictions.html",
            preview=preview
        )

    @app.get("/administracija")
    @admin_required
    def administration():
        return render_template(
            "administration.html",
            categories=get_categories()
        )

    @app.get("/lestvica")
    def leaderboard():
        preview = (
            app.debug
            and not current_user.is_authenticated
            and request.args.get("predogled") == "lestvica"
        )

        if not current_user.is_authenticated and not preview:
            return redirect(url_for("index"))

        period = "season" if request.args.get("period") == "season" else "week"
        faculties = request.args.get("group") == "faculties"
        personal = None

        if preview:
            if faculties:
                rows, personal = faculty_rankings(current_user)
            else:
                rows, personal = student_rankings(
                    current_user, student_stats(), period
                )

        elif faculties:
            rows = lestvica_fakultet()

            if not is_admin():
                personal = next(
                    (
                        row for row in rows
                        if row["faculty_id"] == current_user.faculty_id
                    ),
                    None
                )

        else:
            rows = lestvica_studentov(period)

            if not is_admin():
                personal = next(
                    (
                        row for row in rows
                        if row["user_id"] == current_user.id
                    ),
                    None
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