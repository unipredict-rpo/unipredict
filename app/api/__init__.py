
"""REST API. Vse poti se začnejo z /api."""

from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_login import login_required
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from flask_wtf.csrf import generate_csrf

from app.database import db
from app.models import STANJE_ODPRT, DA, NE
from app.services.auth import register_user, sign_in, sign_out, user_payload
from app.database.poizvedbe import get_faculties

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


@api.get("/events")
def events():
    category = request.args.get("category")

    events = [
        {
            "id": 1,
            "question": "Ali bo jutri deževalo?",
            "criterion": "Uradni podatki ARSO.",
            "category_id": 1,
            "category_name": "Vreme",
            "deadline": "2027-02-19T12:00:00Z",
            "starts_at": "2027-02-19T14:00:00Z",
            "created_at": "2026-12-18T10:00:00Z",
            "status": STANJE_ODPRT,
            "yes_percent": 60
        },
        {
            "id": 2,
            "question": "Ali bo Slovenija zmagala?",
            "criterion": "Uradni rezultat tekme.",
            "category_id": 2,
            "category_name": "Šport",
            "deadline": "2027-02-20T20:00:00Z",
            "starts_at": "2027-02-20T20:45:00Z",
            "created_at": "2026-12-19T10:00:00Z",
            "status": STANJE_ODPRT,
            "yes_percent": 75
        }
    ]

    if category:
        events = [
            event for event in events
            if str(event["category_id"]) == category
        ]

    return jsonify(events), 200


@api.put("/events/<int:event_id>/prediction")
def prediction(event_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Neveljavni JSON podatki."), 400

    answer = data.get("answer")
    stake = data.get("stake")

    if event_id not in [1, 2]:
        return jsonify(error="Dogodek ne obstaja."), 404

    if answer not in [DA, NE]:
        return jsonify(error="Napoved mora biti DA ali NE."), 400

    if type(stake) is not int or stake < 50 or stake > 500 or stake % 50 != 0:
        return jsonify(error="Neveljavno število točk."), 400

    return jsonify(
        id=1,
        user_id=1,
        event_id=event_id,
        answer=answer,
        stake=stake,
        created_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    ), 200
