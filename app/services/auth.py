"""Registracija, prijava, odjava in pravice uporabnikov."""
from datetime import timedelta
from time import time
from functools import wraps

from email_validator import EmailNotValidError, validate_email
from flask import jsonify, session
from flask_login import LoginManager, UserMixin, current_user, login_user, logout_user
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.database import db
from app.models import Faculty, User, VLOGA_ADMIN, VLOGA_STUDENT

login_manager = LoginManager()
csrf = CSRFProtect()

# Tudi pri neznanem e-naslovu preverimo zgoščeno geslo.
# Tako odziv ni takojšen samo zato, ker račun ne obstaja.
_DUMMY_HASH = generate_password_hash("neuporabljeno-testno-geslo")


class AuthError(Exception):
    """Napaka avtentikacije, ki jo API pretvori v odgovor JSON."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class SessionUser(UserMixin):
    """Prilagodi obstoječi model User za Flask-Login brez spremembe tabel."""

    def __init__(self, user):
        self.user = user
        self.id = user.id
        self.email = user.email
        self.username = user.username
        self.role = user.role
        self.faculty_id = user.faculty_id


@login_manager.user_loader
def load_user(user_id):
    """Iz ID-ja v seji pridobi trenutne podatke uporabnika iz baze."""
    if session.get("auth_expires_at", 0) <= time():
        session.clear()
        return None
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return None
    if not 0 < user_id <= 2_147_483_647:
        return None

    user = db.session.get(User, user_id)
    return SessionUser(user) if user is not None else None


@login_manager.unauthorized_handler
def unauthorized():
    return jsonify(error="Za dostop se moraš prijaviti."), 401


def init_auth(app):
    """Vključi seje, preverjanje prijave in zaščito CSRF v aplikaciji."""
    app.config["SESSION_COOKIE_HTTPONLY"] =  True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=24)
    app.config["SESSION_REFRESH_EACH_REQUEST"] = False
    login_manager.init_app(app)
    csrf.init_app(app)

    @app.errorhandler(AuthError)
    def auth_error(error):
        return jsonify(error=str(error)), error.status_code

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return jsonify(error="Manjka ali je neveljaven varnostni žeton CSRF."), 400


def _check_duplicates(email, username):
    if db.session.scalar(db.select(User).filter_by(email=email)) is not None:
        raise AuthError("Ta e-naslov je že v uporabi.", 409)
    if db.session.scalar(db.select(User).filter_by(username=username)) is not None:
        raise AuthError("Ta vzdevek je že v uporabi.", 409)


def register_user(email, username, password, faculty_id):
    """Preveri podatke in v bazi ustvari izključno študentski račun."""
    if not isinstance(email, str) or not email.strip() or len(email.strip()) > 255:
        raise AuthError("Vnesi veljaven e-naslov.")
    try:
        email = validate_email(email.strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        raise AuthError("Vnesi veljaven e-naslov.") from None
    if len(email) > 255:
        raise AuthError("E-naslov je predolg.")

    if not isinstance(username, str):
        raise AuthError("Vnesi veljaven vzdevek.")
        username = username.strip()
    if not 3 <= len(username) <= 20 or not all(
        znak.isascii() and (znak.isalnum() or znak == "_")
        for znak in username
    ):
        raise AuthError("Vzdevek mora imeti 3–20 znakov (črke, številke ali _).")

    username = username.lower()

    if not isinstance(password, str) or not 15 <= len(password) <= 128:
        raise AuthError("Geslo mora imeti od 15 do 128 znakov.")
    if not password.strip():
        raise AuthError("Geslo ne sme biti sestavljeno samo iz presledkov.")

    if type(faculty_id) is not int or not 0 < faculty_id <= 2_147_483_647:
        raise AuthError("Izberi veljavno fakulteto.")
    if db.session.get(Faculty, faculty_id) is None:
        raise AuthError("Izbrana fakulteta ne obstaja.")

    _check_duplicates(email, username)
    user = User(
        email=email,
        username=username,
        password_hash=generate_password_hash(password),
        role=VLOGA_STUDENT,
        faculty_id=faculty_id,
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        # Baza prepreči tudi podvojitev pri dveh hkratnih registracijah.
        db.session.rollback()
        _check_duplicates(email, username)
        if db.session.get(Faculty, faculty_id) is None:
            raise AuthError("Izbrana fakulteta ne obstaja.") from None
        raise
    return user


def sign_in(email, password):
    """Preveri e-naslov in geslo ter ustvari sejo za veljaven račun."""
    if (
        not isinstance(email, str) or not email.strip() or len(email.strip()) > 255
        or not isinstance(password, str) or not 1 <= len(password) <= 128
    ):
        raise AuthError("Vnesi e-naslov in geslo.")

    email = email.strip()
    try:
        email = validate_email(email, check_deliverability=False).normalized
    except EmailNotValidError:
        # Začetni administrator uporablja interni naslov .local.
        pass
    email = email.lower()
    if len(email) > 255:
        raise AuthError("Napačen e-naslov ali geslo.", 401)
    user = db.session.scalar(db.select(User).filter_by(email=email))
    password_hash = user.password_hash if user is not None else _DUMMY_HASH
    correct = check_password_hash(password_hash, password)
    if user is None or not correct:
        # Ne razkrijemo, ali je napačno geslo ali e-naslov.
        raise AuthError("Napačen e-naslov ali geslo.", 401)

    # Odstranimo staro sejo; po prijavi odjemalec pridobi nov CSRF žeton.
    session.clear()
    session.permanent = True
    session["auth_expires_at"] = time() + 24 * 60 * 60
    login_user(SessionUser(user))
    return user


def sign_out():
    """Zaključi trenutno uporabniško sejo."""
    logout_user()
    session.clear()


def require_role(*roles):
    """Dovoli dostop samo prijavljenim uporabnikom z ustrezno vlogo."""
    def decorator(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                raise AuthError("Za dostop se moraš prijaviti.", 401)
            if current_user.role not in roles:
                raise AuthError("Za to dejanje nimaš pravice.", 403)
            return function(*args, **kwargs)
        return wrapped
    return decorator


student_required = require_role(VLOGA_STUDENT)
admin_required = require_role(VLOGA_ADMIN)


def user_payload(user):
    """Podatki za API; zgoščenega gesla nikoli ne pošljemo odjemalcu."""
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "faculty_id": user.faculty_id,
    }
