"""REST API. Vse poti se začnejo z /api."""

from flask import Blueprint, jsonify
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import db

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/health")
def health():
    """Pove, ali delujeta aplikacija in povezava z bazo."""
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return jsonify(status="error", database="unavailable"), 503
    return jsonify(status="ok", database="ok")
