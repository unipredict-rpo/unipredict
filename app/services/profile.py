"""Branje in urejanje profila prijavljenega uporabnika."""
from flask_login import current_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.database import db
from app.models import User
from app.services.auth import AuthError, user_payload


def _user():
    if not current_user.is_authenticated:
        raise AuthError("Za dostop se moraš prijaviti.", 401)
    return current_user.user


def get_profile():
    """Vrne osebne podatke brez gesla."""
    return user_payload(_user())


def _check_username(username, user_id):
    other = db.session.scalar(
        db.select(User.id).where(User.username == username, User.id != user_id)
    )
    if other is not None:
        raise AuthError("Ta vzdevek je že v uporabi.", 409)


def update_profile(data):
    """Sprejme slovar iz PATCH. Vse spremembe shrani skupaj."""
    user = _user()
    allowed = {"username", "current_password", "new_password"}
    if not isinstance(data, dict) or not data or set(data) - allowed:
        raise AuthError("Neveljavni podatki profila.")

    username = user.username
    if "username" in data:
        value = data["username"]
        if not isinstance(value, str):
            raise AuthError("Vnesi veljaven vzdevek.")
        value = value.strip()
        if not 3 <= len(value) <= 20 or not all(
            znak.isalnum() or znak == "_" for znak in value
        ):
            raise AuthError("Vzdevek mora imeti 3–20 znakov (črke, številke ali _).")
        username = value.lower()
        _check_username(username, user.id)

    if "current_password" in data or "new_password" in data:
        old = data.get("current_password")
        new = data.get("new_password")
        if not isinstance(old, str) or not 1 <= len(old) <= 128:
            raise AuthError("Vnesi trenutno geslo.")
        if not isinstance(new, str) or not 15 <= len(new) <= 128:
            raise AuthError("Novo geslo mora imeti od 15 do 128 znakov.")
        if not new.strip():
            raise AuthError("Novo geslo ne sme vsebovati samo presledkov.")
        if not check_password_hash(user.password_hash, old):
            raise AuthError("Trenutno geslo ni pravilno.")
        user.password_hash = generate_password_hash(new)

    user.username = username
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if "username" in data:
            _check_username(username, user.id)
        raise

    # SessionUser hrani tudi svojo kopijo vzdevka.
    current_user.username = user.username
    return user_payload(user)
