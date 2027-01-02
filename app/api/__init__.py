"""REST API. Vse poti se začnejo z /api."""

from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from flask_wtf.csrf import generate_csrf

from app.services.statistics import statistika_studenta
from app.services.auth import student_required
from app.services.profile import get_profile, update_profile
from app.demo_events import event_state

from app.database import db
from app.services.auth import (
    register_user,
    sign_in,
    sign_out,
    user_payload,
    admin_required
)
from app.database.poizvedbe import (
    get_faculties,
    get_event,
    get_prediction,
    list_events,
    list_user_predictions,
    prediction_counts,
    yes_percent
)
from app.services.events import (
    event_payload,
    v_utc,
    create_event,
    update_event,
    delete_event,
    set_result,
    cancel_event,
    EventError
)
from app.services.predictions import (
    submit_prediction,
    prediction_payload,
    PredictionError
)
from app.services.scoring import stanje_tock
from app.services.leaderboards import (
    lestvica_studentov,
    lestvica_fakultet
)

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/health")
def health():
    """Pove, ali delujeta aplikacija in povezava z bazo."""
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return jsonify(status="error", database="unavailable"), 503

    return jsonify(status="ok", database="ok")


@api.get("/auth/csrf")
def csrf_token():
    return jsonify(csrf_token=generate_csrf()), 200


@api.post("/auth/register")
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Neveljavni JSON podatki."), 400

    user = register_user(
        data.get("email"),
        data.get("username"),
        data.get("password"),
        data.get("faculty_id")
    )

    return jsonify(user_payload(user)), 200


@api.post("/auth/login")
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Neveljavni JSON podatki."), 400

    email = data.get("email")
    password = data.get("password")

    user = sign_in(email, password)

    return jsonify(user_payload(user)), 200


@api.post("/auth/logout")
@login_required
def logout():
    sign_out()

    return jsonify(message="Uspešna odjava."), 200


@api.get("/faculties")
def faculties():
    seznam = get_faculties()

    return jsonify([
        {
            "id": fakulteta.id,
            "name": fakulteta.name,
            "short_name": fakulteta.short_name
        }
        for fakulteta in seznam
    ]), 200


def podatki_dogodka(dogodek, stevec):
    podatki = event_payload(dogodek)

    podatki["category_name"] = dogodek.category.name

    podatki["created_at"] = (
        v_utc(dogodek.created_at)
        .isoformat()
        .replace("+00:00", "Z")
    )

    podatki["yes_percent"] = yes_percent(stevec)
    podatki["count"] = stevec["DA"] + stevec["NE"]

    podatki["state"] = event_state(
        v_utc(dogodek.deadline),
        dogodek.status,
        dogodek.result,
        datetime.now(timezone.utc)
    )

    return podatki


@api.get("/events")
def events():
    category = request.args.get("category")
    category_id = None

    if category:
        try:
            category_id = int(category)
        except ValueError:
            return jsonify(error="Neveljavna kategorija."), 400

        if not 0 < category_id <= 2147483647:
            return jsonify(error="Neveljavna kategorija."), 400

    seznam = list_events(category_id=category_id)

    stevci = prediction_counts([
        dogodek.id for dogodek in seznam
    ])

    napovedi = {}

    if current_user.is_authenticated and current_user.role == "student":
        napovedi = {
            napoved.event_id: napoved
            for napoved in list_user_predictions(current_user.id)
        }

    rezultat = []

    for dogodek in seznam:
        podatki = podatki_dogodka(
            dogodek, stevci[dogodek.id]
        )

        napoved = napovedi.get(dogodek.id)

        podatki["my_prediction"] = (
            prediction_payload(napoved)
            if napoved is not None
            else None
        )

        rezultat.append(podatki)

    return jsonify(rezultat), 200


@api.get("/events/<int:event_id>")
def event_detail(event_id):
    if not 0 < event_id <= 2147483647:
        return jsonify(error="Dogodek ne obstaja."), 404

    dogodek = get_event(event_id)

    if dogodek is None:
        return jsonify(error="Dogodek ne obstaja."), 404

    stevci = prediction_counts([dogodek.id])
    podatki = podatki_dogodka(dogodek, stevci[dogodek.id])

    podatki["result"] = dogodek.result
    podatki["result_source"] = dogodek.result_source
    podatki["my_prediction"] = None
    podatki["balance"] = None

    if current_user.is_authenticated and current_user.role == "student":
        napoved = get_prediction(current_user.id, event_id)

        if napoved is not None:
            podatki["my_prediction"] = prediction_payload(napoved)

        podatki["balance"] = stanje_tock(current_user.id)

    return jsonify(podatki), 200


@api.post("/events")
@admin_required
def add_event():
    data = request.get_json(silent=True)

    try:
        dogodek = create_event(data, current_user.id)
    except EventError as error:
        db.session.rollback()
        return jsonify(error=str(error)), error.status_code

    stevci = prediction_counts([dogodek.id])

    return jsonify(
        podatki_dogodka(dogodek, stevci[dogodek.id])
    ), 201


@api.patch("/events/<int:event_id>")
@admin_required
def edit_event(event_id):
    if not 0 < event_id <= 2147483647:
        return jsonify(error="Dogodek ne obstaja."), 404

    data = request.get_json(silent=True)

    try:
        dogodek = update_event(event_id, data)
    except EventError as error:
        db.session.rollback()
        return jsonify(error=str(error)), error.status_code

    stevci = prediction_counts([dogodek.id])

    return jsonify(
        podatki_dogodka(dogodek, stevci[dogodek.id])
    ), 200


@api.delete("/events/<int:event_id>")
@admin_required
def remove_event(event_id):
    if not 0 < event_id <= 2147483647:
        return jsonify(error="Dogodek ne obstaja."), 404

    try:
        delete_event(event_id)
    except EventError as error:
        db.session.rollback()
        return jsonify(error=str(error)), error.status_code

    return jsonify(message="Dogodek je uspešno izbrisan."), 200


@api.put("/events/<int:event_id>/result")
@admin_required
def event_result(event_id):
    if not 0 < event_id <= 2147483647:
        return jsonify(error="Dogodek ne obstaja."), 404

    data = request.get_json(silent=True)

    try:
        dogodek = set_result(event_id, data)
    except EventError as error:
        db.session.rollback()
        return jsonify(error=str(error)), error.status_code

    stevci = prediction_counts([dogodek.id])

    return jsonify(
        podatki_dogodka(dogodek, stevci[dogodek.id])
    ), 200


@api.post("/events/<int:event_id>/cancel")
@admin_required
def event_cancel(event_id):
    if not 0 < event_id <= 2147483647:
        return jsonify(error="Dogodek ne obstaja."), 404

    try:
        dogodek = cancel_event(event_id)
    except EventError as error:
        db.session.rollback()
        return jsonify(error=str(error)), error.status_code

    stevci = prediction_counts([dogodek.id])

    return jsonify(
        podatki_dogodka(dogodek, stevci[dogodek.id])
    ), 200


@api.put("/events/<int:event_id>/prediction")
@login_required
def prediction(event_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Neveljavni JSON podatki."), 400

    if not 0 < event_id <= 2147483647:
        return jsonify(error="Dogodek ne obstaja."), 404

    try:
        napoved = submit_prediction(
            current_user.id,
            event_id,
            data.get("answer"),
            data.get("stake")
        )
    except PredictionError as error:
        db.session.rollback()
        return jsonify(error=str(error)), error.status_code

    podatki = prediction_payload(napoved)
    podatki["balance"] = stanje_tock(current_user.id)

    return jsonify(podatki), 200


@api.get("/leaderboards/students")
@login_required
def student_leaderboard():
    period = request.args.get("period", "week")

    if period not in ("week", "season"):
        return jsonify(error="Neveljavno obdobje."), 400

    lestvica = lestvica_studentov(period)

    return jsonify(lestvica), 200


@api.get("/leaderboards/faculties")
@login_required
def faculty_leaderboard():
    lestvica = lestvica_fakultet()

    return jsonify(lestvica), 200


@api.get("/profile/statistics")
@student_required
def profile_statistics():
    zdaj = datetime.now(timezone.utc)

    statistika = statistika_studenta(
        current_user.id, cas=zdaj
    )

    napovedi = list_user_predictions(current_user.id)

    dogodki = {
        napoved.event_id: napoved.event
        for napoved in napovedi
    }

    for row in statistika["history"]:
        dogodek = dogodki[row["event_id"]]

        row["category"] = dogodek.category.name

        row["state"] = event_state(
            v_utc(dogodek.deadline),
            dogodek.status,
            dogodek.result,
            zdaj
        )

    return jsonify(statistika), 200


@api.get("/profile")
@login_required
def profile():
    return jsonify(get_profile()), 200


@api.patch("/profile")
@login_required
def profile_update():
    data = request.get_json(silent=True)

    return jsonify(update_profile(data)), 200