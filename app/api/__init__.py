"""REST API. Vse poti se začnejo z /api."""

from flask import Blueprint, jsonify

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/health")
def health():
    """Pove, ali aplikacija deluje."""
    return jsonify(status="ok")
